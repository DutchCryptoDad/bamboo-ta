"""Reusable indicator pipelines for Bamboo-TA DataFrames.

``IndicatorPipeline`` calculates a named collection of public Bamboo-TA
indicators and appends their tabular outputs to a copy of an input DataFrame.
It does not create trading signals, place orders, or perform backtests.

``Strategy`` remains an alias for backward compatibility.
"""

from __future__ import annotations

import inspect
import multiprocessing as mp
import types
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor, TimeoutError as WorkerTimeout
from contextlib import nullcontext
from graphlib import CycleError, TopologicalSorter
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Literal, Mapping, Union, get_args, get_origin, get_type_hints

import pandas as pd

from bamboo_ta._options import normalize_alias, validate_options, validate_policy
from bamboo_ta.testing import public_indicator_registry, validate_indicator_result


ErrorMode = Literal["raise", "collect"]

DEFAULT_SERIES_COLUMNS: dict[str, str] = {
    "open_": "open",
    "open_series": "open",
    "high": "high",
    "high_series": "high",
    "low": "low",
    "low_series": "low",
    "close": "close",
    "close_series": "close",
    "price": "close",
    "price_series": "close",
    "source_series": "close",
    "volume": "volume",
    "volume_series": "volume",
}

PRIMARY_SOURCE_PARAMETERS = {
    "close",
    "close_series",
    "price",
    "price_series",
    "source_series",
}


class IndicatorExecutionError(RuntimeError):
    """Raised when an indicator cannot be calculated or appended safely."""


@dataclass(frozen=True)
class IndicatorConfig:
    """Validated configuration for one public indicator."""

    name: str
    params: dict[str, Any] = field(default_factory=dict)
    column: str | None = None
    columns: dict[str, str] = field(default_factory=dict)
    alias: str | None = None

    def __repr__(self) -> str:
        configured = dict(self.params)
        if self.alias:
            configured["alias"] = self.alias
        if self.column is not None:
            configured["column"] = self.column
        if self.columns:
            configured["columns"] = self.columns
        params = ", ".join(f"{key}={value!r}" for key, value in configured.items())
        return f"IndicatorConfig({self.name}({params}))"


@lru_cache(maxsize=1)
def _public_indicators() -> dict[str, Any]:
    registry = public_indicator_registry()
    if registry.errors:
        details = "; ".join(f"{export}: {reason}" for export, reason in registry.errors.items())
        raise RuntimeError(f"Invalid bamboo_ta public indicator registry: {details}")
    return registry.indicators


def public_indicator(name: str) -> Any:
    """Resolve a function from the authoritative public indicator registry."""
    try:
        return _public_indicators()[name]
    except KeyError as exc:
        raise ValueError(f"Unknown public indicator: {name!r}") from exc


def clear_indicator_registry_cache() -> None:
    """Clear cached public callables after temporary runtime instrumentation."""
    _public_indicators.cache_clear()


def _is_series_parameter(function: Any, parameter: inspect.Parameter) -> bool:
    try:
        annotations = get_type_hints(function)
    except (NameError, TypeError):
        annotations = {}
    annotation = annotations.get(parameter.name, parameter.annotation)
    if annotation is pd.Series:
        return True
    origin = get_origin(annotation)
    return origin in (types.UnionType, Union) and any(
        argument is pd.Series for argument in get_args(annotation)
    )


def _validate_market_index(function: Any, index: pd.Index, params: Mapping[str, Any]) -> None:
    """Reject panels on another clock before pandas can silently union indexes.

    Breadth calculations can take only an external panel, with no OHLCV
    argument through which the usual Series alignment check could see the
    host index. Check explicit inputs on both frame routes.
    """
    if function.__module__.startswith("bamboo_ta.analytics."):
        for key, value in params.items():
            if isinstance(value, (pd.Series, pd.DataFrame)) and not value.index.equals(index):
                raise ValueError(f"{function.__name__}: {key} must match the frame index")


def bind_indicator_inputs(
    function: Any,
    frame: pd.DataFrame,
    *,
    params: Mapping[str, Any] | None = None,
    column: str | None = None,
    columns: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Bind annotated Series parameters to DataFrame columns by signature.

    ``column`` overrides the primary close/price/source input. ``columns`` maps
    any Series parameter name to an explicit DataFrame column, which supports
    less common indicators without adding special cases to the pipeline.
    """
    call_kwargs = dict(params or {})
    normalize_alias(function.__name__, call_kwargs)
    _validate_market_index(function, frame.index, call_kwargs)
    sources = _input_columns(function, frame, call_kwargs, column, columns)
    for parameter, name in sources.items():
        if parameter == "df":
            call_kwargs["df"] = frame[[name]].copy()
            call_kwargs["column"] = name
        else:
            call_kwargs[parameter] = frame[name].copy()
    try:
        inspect.signature(function).bind(**call_kwargs)
    except TypeError as exc:
        raise ValueError(f"Invalid inputs for {function.__name__}: {exc}") from exc
    return call_kwargs


class _MissingColumns(ValueError):
    def __init__(self, function: Any, names: list[str]):
        self.names = tuple(dict.fromkeys(names))
        super().__init__(
            f"DataFrame is missing required columns for {function.__name__}: "
            + ", ".join(self.names)
        )


def _input_columns(
    function: Any,
    frame: pd.DataFrame | Mapping[str, pd.Series],
    params: Mapping[str, Any] | None,
    column: str | None,
    columns: Mapping[str, str] | None,
) -> dict[str, str]:
    """Resolve dependencies without copying the input data."""
    signature = inspect.signature(function)
    if function.__name__ == "tos_standard_deviation_all" and "df" not in (params or {}):
        source = column or "close"
        if source not in frame:
            raise _MissingColumns(function, [source])
        return {"df": source}
    sources: dict[str, str] = {}
    explicit_columns = dict(columns or {})
    unknown_mappings = set(explicit_columns).difference(signature.parameters)
    if unknown_mappings:
        names = ", ".join(sorted(unknown_mappings))
        raise ValueError(f"Unknown column mapping for {function.__name__}: {names}")

    missing_columns: list[str] = []
    unsupported_required: list[str] = []
    for parameter in signature.parameters.values():
        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        if parameter.name in (params or {}) or not _is_series_parameter(function, parameter):
            continue

        source_column = explicit_columns.get(
            parameter.name,
            DEFAULT_SERIES_COLUMNS.get(parameter.name),
        )
        if parameter.name in PRIMARY_SOURCE_PARAMETERS and column is not None:
            source_column = column
        if source_column is None:
            if parameter.default is inspect.Parameter.empty:
                unsupported_required.append(parameter.name)
            continue
        if source_column not in frame:
            if (
                parameter.default is inspect.Parameter.empty
                or parameter.name in explicit_columns
                or (parameter.name in PRIMARY_SOURCE_PARAMETERS and column is not None)
            ):
                missing_columns.append(source_column)
            continue
        sources[parameter.name] = source_column

    if unsupported_required:
        names = ", ".join(unsupported_required)
        raise ValueError(
            f"Cannot infer DataFrame columns for {function.__name__} parameters: "
            f"{names}; provide columns={{parameter: column}}"
        )
    if missing_columns:
        raise _MissingColumns(function, missing_columns)
    return sources


def _validate_indicator_parameters(
    function: Any,
    params: Mapping[str, Any],
) -> None:
    """Reject unknown configuration parameters before a pipeline is run."""
    signature = inspect.signature(function)
    try:
        signature.bind_partial(**params)
    except TypeError as exc:
        replacements: list[str] = []
        if (
            "length" in params
            and "length" not in signature.parameters
            and "period" in signature.parameters
        ):
            replacements.append("use 'period' instead of 'length'")
        if (
            "std" in params
            and "std" not in signature.parameters
            and "std_dev" in signature.parameters
        ):
            replacements.append("use 'std_dev' instead of 'std'")
        hint = f" ({'; '.join(replacements)})" if replacements else ""
        valid = ", ".join(signature.parameters)
        raise ValueError(
            f"Invalid parameters for {function.__name__}: {exc}{hint}. Valid parameters: {valid}"
        ) from exc
    missing = [
        parameter.name
        for parameter in signature.parameters.values()
        if parameter.default is inspect.Parameter.empty
        and not (function.__name__ == "tos_standard_deviation_all" and parameter.name == "df")
        and parameter.name not in params
        and not _is_series_parameter(function, parameter)
        and parameter.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    ]
    if missing:
        raise ValueError(
            f"Missing required parameters for {function.__name__}: {', '.join(missing)}"
        )


def _process_task(name: str, kwargs: dict[str, Any]) -> Any:
    """Worker payloads contain only bound inputs and scalar options."""
    function = public_indicator(name)
    return validate_indicator_result(function, function(**kwargs))


def _tabular_parts(result: Any) -> list[pd.Series | pd.DataFrame]:
    if isinstance(result, (pd.Series, pd.DataFrame)):
        return [result]
    if isinstance(result, tuple):
        # Match the DataFrame accessor contract: tuple-returning indicators
        # expose their first tabular component for appending while the exact
        # complete tuple remains available through get_result().
        for item in result:
            parts = _tabular_parts(item)
            if parts:
                return parts
        return []
    return []


def _calculate_ready(
    ready: dict[int, dict[str, str]],
    configs: list[IndicatorConfig],
    available: Mapping[str, pd.Series],
    pool: ProcessPoolExecutor | None,
    workers: int,
) -> Iterator[tuple[int, Any]]:
    """Submit at most one batch at a time and yield in declaration order."""
    positions = list(ready)
    if len(positions) == 1:
        pool = None
    batch = workers if pool else 1
    for start in range(0, len(positions), batch):
        tasks = {}
        for i in positions[start : start + batch]:
            config = configs[i]
            kwargs = dict(config.params)
            for arg, key in ready[i].items():
                if arg == "df":
                    kwargs.update(df=available[key].to_frame(name=key), column=key)
                else:
                    kwargs[arg] = available[key].copy()
            try:
                if pool is None:
                    tasks[i] = _process_task(config.name, kwargs)
                else:
                    tasks[i] = pool.submit(_process_task, config.name, kwargs)
            except Exception as exc:
                tasks[i] = exc

        for i, task in tasks.items():
            if pool is None or isinstance(task, Exception):
                yield i, task
                continue
            try:
                result = task.result(timeout=300)
            except WorkerTimeout as exc:
                task.cancel()
                result = TimeoutError(f"Worker timeout after 300 seconds: {exc}")
            except Exception as exc:
                result = exc
            yield i, result


def _outputs(config: IndicatorConfig, result: Any) -> dict[str, pd.Series]:
    """Rename only the output columns, leaving the raw result intact."""
    additions: dict[str, pd.Series] = {}
    for part in _tabular_parts(result):
        if isinstance(part, pd.Series):
            additions[config.alias or str(part.name or config.name)] = part
        else:
            for column, series in part.items():
                name = f"{config.alias}_{column}" if config.alias else str(column)
                if name in additions:
                    raise ValueError(
                        f"Indicator {config.name!r} produced duplicate columns: {name}"
                    )
                additions[name] = series
    return additions


def _blocked_errors(
    configs: list[IndicatorConfig], blocked: dict[int, _MissingColumns]
) -> dict[int, Exception]:
    """Explain explicit alias cycles separately from unavailable columns."""
    owners = {cfg.alias: i for i, cfg in enumerate(configs) if cfg.alias}
    graph = {
        i: {owners[name] for name in error.names if name in owners} for i, error in blocked.items()
    }
    errors: dict[int, Exception] = dict(blocked)
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        cycle = exc.args[1]
        path = " -> ".join(str(configs[i].alias) for i in cycle)
        for i in cycle:
            errors[i] = ValueError(f"Dependency cycle: {path}")
    return errors


class IndicatorPipeline:
    """A named, reusable collection of Bamboo-TA indicator calculations.

    The preferred form stores configuration independently of market data::

        pipeline = IndicatorPipeline("standard-volatility")
        pipeline.add("average_true_range", length=14)
        result = pipeline.run(frame)

    For backward compatibility, a DataFrame may still be passed to the
    constructor and omitted from :meth:`run`.
    """

    def __init__(
        self,
        frame_or_name: pd.DataFrame | str | None = None,
        name: str | None = None,
        *,
        df: pd.DataFrame | None = None,
        lookahead: bool | None = None,
    ) -> None:
        validate_policy(lookahead)
        self.lookahead = lookahead
        if df is not None:
            if frame_or_name is not None:
                raise TypeError("Pass the input DataFrame once")
            frame_or_name = df
        if isinstance(frame_or_name, pd.DataFrame):
            self.df: pd.DataFrame | None = frame_or_name.copy()
            self.name = name or "Bamboo-TA Indicator Pipeline"
        elif isinstance(frame_or_name, str):
            if name is not None:
                raise TypeError("Pass the pipeline name once, not as two arguments")
            self.df = None
            self.name = frame_or_name
        elif frame_or_name is None:
            self.df = None
            self.name = name or "Bamboo-TA Indicator Pipeline"
        else:
            raise TypeError("IndicatorPipeline expects a DataFrame, name, or no argument")

        self.indicators: list[IndicatorConfig] = []
        self.results: pd.DataFrame | None = None
        self._indicator_results: dict[int, Any] = {}
        self._execution_log: list[dict[str, Any]] = []

    def add(
        self,
        indicator_name: str,
        column: str | None = None,
        *,
        columns: Mapping[str, str] | None = None,
        alias: str | None = None,
        **params: Any,
    ) -> "IndicatorPipeline":
        """Validate and add a public indicator configuration."""
        function = public_indicator(indicator_name)
        if alias is not None:
            if not isinstance(alias, str) or not alias.strip() or alias != alias.strip():
                raise ValueError("An alias must be a non-empty name without surrounding spaces")
            if alias in _public_indicators() or any(cfg.alias == alias for cfg in self.indicators):
                raise ValueError(f"Duplicate or reserved alias: {alias!r}")
        if self.lookahead is not None:
            if "lookahead" in params and params["lookahead"] is not self.lookahead:
                raise ValueError("Indicator lookahead conflicts with pipeline policy")
            params["lookahead"] = self.lookahead
        normalize_alias(function.__name__, params)
        validate_options(function.__name__, params)
        # Frame utilities use column as a literal argument on their supplied frame.
        if (
            column is not None
            and "df" in params
            and "column" in inspect.signature(function).parameters
        ):
            params["column"] = column
        _validate_indicator_parameters(function, params)
        column_map = dict(columns or {})
        if not all(
            isinstance(key, str) and isinstance(value, str) for key, value in column_map.items()
        ):
            raise TypeError("columns must map indicator parameter names to DataFrame column names")
        unknown_mappings = set(column_map).difference(inspect.signature(function).parameters)
        if unknown_mappings:
            names = ", ".join(sorted(unknown_mappings))
            raise ValueError(f"Unknown column mapping for {indicator_name}: {names}")
        invalid_mappings = [
            parameter_name
            for parameter_name in column_map
            if not _is_series_parameter(
                function,
                inspect.signature(function).parameters[parameter_name],
            )
        ]
        if invalid_mappings:
            names = ", ".join(sorted(invalid_mappings))
            raise ValueError(
                f"Column mappings require Series parameters for {indicator_name}: {names}"
            )
        self._reset_results()
        self.indicators.append(
            IndicatorConfig(
                name=indicator_name,
                params=dict(params),
                column=column,
                columns=column_map,
                alias=alias,
            )
        )
        return self

    def remove(self, indicator_name: str) -> "IndicatorPipeline":
        """Remove every configuration with the supplied indicator name."""
        self.indicators = [
            item for item in self.indicators if indicator_name not in (item.name, item.alias)
        ]
        self._reset_results()
        return self

    def clear(self) -> "IndicatorPipeline":
        """Remove all configurations and previous execution results."""
        self.indicators = []
        self._reset_results()
        return self

    def _reset_results(self) -> None:
        self.results = None
        self._indicator_results = {}
        self._execution_log = []

    def run(
        self,
        frame: pd.DataFrame | None = None,
        *,
        errors: ErrorMode = "raise",
        multiprocess: bool = False,
        num_processes: int | None = None,
        show_progress: bool = True,
    ) -> pd.DataFrame:
        """Calculate configured indicators and return input plus result columns."""
        self._reset_results()
        if errors not in {"raise", "collect"}:
            raise ValueError("errors must be 'raise' or 'collect'")
        if not self.indicators:
            raise RuntimeError("Pipeline has no indicators. Use .add() first.")
        source = frame if frame is not None else self.df
        if source is None:
            raise ValueError("run() requires a DataFrame")
        if not isinstance(source, pd.DataFrame):
            raise TypeError("run() expects a pandas DataFrame")

        if not source.columns.is_unique:
            raise ValueError("Pipeline input has duplicate column names")
        if multiprocess and num_processes is not None and num_processes < 1:
            raise ValueError("num_processes must be positive")
        if show_progress:
            print(f"Running {self.name} with {len(self.indicators)} indicators...")

        pending = dict(enumerate(self.indicators))
        # Series are borrowed here and copied only for the tasks that read them.
        available = dict(source.items())
        additions: dict[int, dict[str, pd.Series]] = {}
        workers = min(num_processes or mp.cpu_count(), len(pending)) if multiprocess else 1
        parallel = multiprocess and workers > 1

        def failed(i: int, exc: Exception) -> None:
            config = pending.pop(i)
            self._record_error(config, exc, i + 1, show_progress)
            if errors == "raise":
                raise IndicatorExecutionError(f"{config.name} failed: {exc}") from exc

        # A wave may read only the source and successfully completed waves.
        # Keep the executor for this run and bound pending payloads by worker count.
        with ProcessPoolExecutor(max_workers=workers) if parallel else nullcontext() as pool:
            while pending:
                ready: dict[int, dict[str, str]] = {}
                blocked: dict[int, _MissingColumns] = {}
                for i, cfg in list(pending.items()):
                    try:
                        function = public_indicator(cfg.name)
                        _validate_market_index(function, source.index, cfg.params)
                        ready[i] = _input_columns(
                            function, available, cfg.params, cfg.column, cfg.columns
                        )
                    except _MissingColumns as exc:
                        blocked[i] = exc
                    except ValueError as exc:
                        failed(i, exc)

                if not ready:
                    for i, error in _blocked_errors(self.indicators, blocked).items():
                        failed(i, error)
                    break

                for i, result in _calculate_ready(ready, self.indicators, available, pool, workers):
                    cfg = pending[i]
                    if isinstance(result, Exception):
                        failed(i, result)
                        continue
                    try:
                        outputs = _outputs(cfg, result)
                        collisions = sorted(available.keys() & outputs.keys())
                        if collisions:
                            raise ValueError(
                                "would overwrite existing columns: " + ", ".join(collisions)
                            )
                    except ValueError as exc:
                        failed(i, exc)
                        continue
                    pending.pop(i)
                    available.update(outputs)
                    additions[i] = outputs
                    self._indicator_results[i] = result
                    self._execution_log.append(
                        {
                            "indicator": cfg.name,
                            "position": i + 1,
                            "alias": cfg.alias,
                            "status": "success",
                            "params": dict(cfg.params),
                            "columns": list(outputs),
                        }
                    )
                    if show_progress:
                        print(f"  [{i + 1}/{len(self.indicators)}] ✓ {cfg.name}")

        # Materialize once in configuration order, even for forward references.
        parts = [source]
        for i in sorted(additions):
            parts.extend(series.rename(name) for name, series in additions[i].items())
        self.results = pd.concat(parts, axis=1) if len(parts) > 1 else source.copy()
        if show_progress:
            print(f"✓ Pipeline complete. {len(self.results.columns)} total columns.")
        return self.results

    def _record_error(
        self,
        config: IndicatorConfig,
        error: BaseException,
        position: int,
        show_progress: bool,
    ) -> None:
        self._execution_log.append(
            {
                "indicator": config.name,
                "position": position,
                "alias": config.alias,
                "status": "error",
                "params": dict(config.params),
                "error": str(error),
            }
        )
        if show_progress:
            print(f"  [{position}/{len(self.indicators)}] ✗ {config.name} ({str(error)[:80]})")

    def get_result(self, indicator_name: str, *, occurrence: int | None = None) -> Any:
        """Retrieve an alias or the zero-based occurrence of a configured indicator."""
        matches = [
            i for i, cfg in enumerate(self.indicators) if indicator_name in (cfg.name, cfg.alias)
        ]
        if occurrence is None:
            if len(matches) > 1:
                raise ValueError(
                    f"Result {indicator_name!r} is ambiguous. Use an alias or occurrence."
                )
            occurrence = 0
        if type(occurrence) is not int or occurrence < 0:
            raise ValueError("occurrence must be a non-negative integer")
        try:
            return self._indicator_results[matches[occurrence]]
        except (KeyError, IndexError) as exc:
            raise KeyError(f"No successful result recorded for {indicator_name!r}") from exc

    def get_log(self) -> list[dict[str, Any]]:
        """Return a copy of the most recent execution log."""
        return [dict(item) for item in self._execution_log]

    def summary(self) -> dict[str, Any]:
        """Return counts and execution details from the most recent run."""
        if not self._execution_log:
            return {"status": "not_run"}
        successful = sum(item["status"] == "success" for item in self._execution_log)
        return {
            "name": self.name,
            "total_indicators": len(self.indicators),
            "successful": successful,
            "failed": len(self._execution_log) - successful,
            "input_rows": len(self.results) if self.results is not None else 0,
            "output_columns": len(self.results.columns) if self.results is not None else 0,
            "execution_log": self.get_log(),
        }

    def __repr__(self) -> str:
        return f"IndicatorPipeline(name={self.name!r}, indicators={len(self.indicators)})"

    def __str__(self) -> str:
        configured = "\n  ".join(f"- {item!r}" for item in self.indicators)
        return (
            f"Indicator Pipeline: {self.name}\n"
            f"Indicators ({len(self.indicators)}):\n  {configured or '(none)'}"
        )


# Backward-compatible public name. Existing ``bta.Strategy(df)`` code keeps
# working while new documentation uses the more accurate name.
Strategy = IndicatorPipeline


__all__ = [
    "IndicatorConfig",
    "IndicatorExecutionError",
    "IndicatorPipeline",
    "Strategy",
    "bind_indicator_inputs",
    "clear_indicator_registry_cache",
    "public_indicator",
]
