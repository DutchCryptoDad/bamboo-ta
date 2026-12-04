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
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Literal, Mapping, Union, get_args, get_origin, get_type_hints

import pandas as pd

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

    def __repr__(self) -> str:
        configured = dict(self.params)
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
        details = "; ".join(
            f"{export}: {reason}" for export, reason in registry.errors.items()
        )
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
    signature = inspect.signature(function)
    call_kwargs = dict(params or {})
    explicit_columns = dict(columns or {})
    unknown_mappings = set(explicit_columns).difference(signature.parameters)
    if unknown_mappings:
        names = ", ".join(sorted(unknown_mappings))
        raise ValueError(
            f"Unknown column mapping for {function.__name__}: {names}"
        )

    missing_columns: list[str] = []
    unsupported_required: list[str] = []
    for parameter in signature.parameters.values():
        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        if parameter.name in call_kwargs or not _is_series_parameter(function, parameter):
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
        if source_column not in frame.columns:
            if parameter.default is inspect.Parameter.empty:
                missing_columns.append(source_column)
            continue
        call_kwargs[parameter.name] = frame[source_column].copy()

    if unsupported_required:
        names = ", ".join(unsupported_required)
        raise ValueError(
            f"Cannot infer DataFrame columns for {function.__name__} parameters: "
            f"{names}; provide columns={{parameter: column}}"
        )
    if missing_columns:
        names = ", ".join(dict.fromkeys(missing_columns))
        raise ValueError(
            f"DataFrame is missing required columns for {function.__name__}: {names}"
        )

    try:
        signature.bind(**call_kwargs)
    except TypeError as exc:
        raise ValueError(f"Invalid inputs for {function.__name__}: {exc}") from exc
    return call_kwargs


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
        if "length" in params and "length" not in signature.parameters and "period" in signature.parameters:
            replacements.append("use 'period' instead of 'length'")
        if "std" in params and "std" not in signature.parameters and "std_dev" in signature.parameters:
            replacements.append("use 'std_dev' instead of 'std'")
        hint = f" ({'; '.join(replacements)})" if replacements else ""
        valid = ", ".join(signature.parameters)
        raise ValueError(
            f"Invalid parameters for {function.__name__}: {exc}{hint}. "
            f"Valid parameters: {valid}"
        ) from exc
    missing = [
        parameter.name
        for parameter in signature.parameters.values()
        if parameter.default is inspect.Parameter.empty
        and parameter.name not in params
        and not _is_series_parameter(function, parameter)
        and parameter.kind
        not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    ]
    if missing:
        raise ValueError(
            f"Missing required parameters for {function.__name__}: "
            f"{', '.join(missing)}"
        )


def _calculate_indicator(
    frame: pd.DataFrame,
    config: IndicatorConfig,
) -> Any:
    function = public_indicator(config.name)
    kwargs = bind_indicator_inputs(
        function,
        frame,
        params=config.params,
        column=config.column,
        columns=config.columns,
    )
    return validate_indicator_result(function, function(**kwargs))


def _process_task(task: tuple[pd.DataFrame, IndicatorConfig]) -> Any:
    """Pickle-friendly multiprocessing entry point."""
    return _calculate_indicator(*task)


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


def _append_result(
    frame: pd.DataFrame,
    indicator_name: str,
    result: Any,
) -> tuple[pd.DataFrame, list[str]]:
    """Append tabular result components without overwriting existing columns."""
    additions: list[tuple[str, pd.Series]] = []
    for part in _tabular_parts(result):
        if isinstance(part, pd.Series):
            name = part.name or indicator_name
            additions.append((str(name), part))
        else:
            additions.extend((str(name), part[name]) for name in part.columns)

    names = [name for name, _ in additions]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    collisions = sorted(set(names).intersection(frame.columns))
    if duplicates:
        raise ValueError(
            f"Indicator {indicator_name!r} produced duplicate columns: "
            f"{', '.join(duplicates)}"
        )
    if collisions:
        raise ValueError(
            f"Indicator {indicator_name!r} would overwrite existing columns: "
            f"{', '.join(collisions)}"
        )
    if not additions:
        return frame, names
    addition_frame = pd.concat(
        [series.rename(name) for name, series in additions],
        axis=1,
    )
    return pd.concat([frame, addition_frame], axis=1), names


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
    ) -> None:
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
        self._indicator_results: dict[str, Any] = {}
        self._execution_log: list[dict[str, Any]] = []

    def add(
        self,
        indicator_name: str,
        column: str | None = None,
        *,
        columns: Mapping[str, str] | None = None,
        **params: Any,
    ) -> "IndicatorPipeline":
        """Validate and add a public indicator configuration."""
        function = public_indicator(indicator_name)
        _validate_indicator_parameters(function, params)
        column_map = dict(columns or {})
        if not all(isinstance(key, str) and isinstance(value, str) for key, value in column_map.items()):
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
        self.indicators.append(
            IndicatorConfig(
                name=indicator_name,
                params=dict(params),
                column=column,
                columns=column_map,
            )
        )
        return self

    def remove(self, indicator_name: str) -> "IndicatorPipeline":
        """Remove every configuration with the supplied indicator name."""
        self.indicators = [item for item in self.indicators if item.name != indicator_name]
        return self

    def clear(self) -> "IndicatorPipeline":
        """Remove all configurations and previous execution results."""
        self.indicators = []
        self.results = None
        self._indicator_results = {}
        self._execution_log = []
        return self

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
        if errors not in {"raise", "collect"}:
            raise ValueError("errors must be 'raise' or 'collect'")
        if not self.indicators:
            raise RuntimeError("Pipeline has no indicators. Use .add() first.")
        source = frame if frame is not None else self.df
        if source is None:
            raise ValueError("run() requires a DataFrame")
        if not isinstance(source, pd.DataFrame):
            raise TypeError("run() expects a pandas DataFrame")

        output = source.copy()
        self._execution_log = []
        self._indicator_results = {}
        if show_progress:
            print(f"Running {self.name} with {len(self.indicators)} indicators...")

        if multiprocess and len(self.indicators) > 1:
            calculated = self._calculate_multiprocess(source, num_processes)
        else:
            calculated = (
                (config, self._calculate_safely(output, config))
                for config in self.indicators
            )

        for position, (config, outcome) in enumerate(calculated, start=1):
            if isinstance(outcome, BaseException):
                self._record_error(config, outcome, position, show_progress)
                if errors == "raise":
                    raise IndicatorExecutionError(
                        f"{config.name} failed: {outcome}"
                    ) from outcome
                continue
            try:
                output, appended = _append_result(output, config.name, outcome)
            except Exception as exc:
                self._record_error(config, exc, position, show_progress)
                if errors == "raise":
                    raise IndicatorExecutionError(
                        f"{config.name} failed: {exc}"
                    ) from exc
                continue

            self._indicator_results[config.name] = outcome
            self._execution_log.append(
                {
                    "indicator": config.name,
                    "status": "success",
                    "params": dict(config.params),
                    "columns": appended,
                }
            )
            if show_progress:
                print(f"  [{position}/{len(self.indicators)}] ✓ {config.name}")

        self.results = output
        if show_progress:
            print(f"✓ Pipeline complete. {len(output.columns)} total columns.")
        return output

    @staticmethod
    def _calculate_safely(frame: pd.DataFrame, config: IndicatorConfig) -> Any:
        try:
            return _calculate_indicator(frame, config)
        except Exception as exc:
            return exc

    def _calculate_multiprocess(
        self,
        frame: pd.DataFrame,
        num_processes: int | None,
    ) -> list[tuple[IndicatorConfig, Any]]:
        workers = num_processes or mp.cpu_count()
        tasks = [(frame.copy(), config) for config in self.indicators]
        outcomes: list[tuple[IndicatorConfig, Any]] = []
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(_process_task, task) for task in tasks]
            for config, future in zip(self.indicators, futures):
                try:
                    outcome = future.result(timeout=300)
                except Exception as exc:
                    outcome = exc
                outcomes.append((config, outcome))
        return outcomes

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
                "status": "error",
                "params": dict(config.params),
                "error": str(error),
            }
        )
        if show_progress:
            print(
                f"  [{position}/{len(self.indicators)}] ✗ "
                f"{config.name} ({str(error)[:80]})"
            )

    def get_result(self, indicator_name: str) -> Any:
        """Return the exact raw result from the most recent successful run."""
        try:
            return self._indicator_results[indicator_name]
        except KeyError as exc:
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
        return (
            f"IndicatorPipeline(name={self.name!r}, "
            f"indicators={len(self.indicators)})"
        )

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
