#!/usr/bin/env python3
"""Generate and compare authoritative Bamboo-TA calculation baselines.

Normal verification is read-only::

    python tools/indicator_baselines.py compare

Candidate artifacts can be reviewed without replacing the authoritative files::

    python tools/indicator_baselines.py diff \
        --candidate-baseline /tmp/indicator_baselines.json.gz \
        --candidate-manifest /tmp/indicator_baseline_manifest.json \
        --expect-changed relative_strength_index

Regeneration is deliberately gated and must name both review outputs::

    python tools/indicator_baselines.py generate --review \
        --output tests/baselines/indicator_baselines.json.gz \
        --manifest-output tests/baselines/indicator_baseline_manifest.json
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import inspect
import json
import math
import re
import sys
import types
import warnings
from contextlib import redirect_stdout
from dataclasses import dataclass
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any, Sequence, Union, get_args, get_origin, get_type_hints

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

from tools.validation_profiles import PROFILES  # noqa: E402
import bamboo_ta as bta  # noqa: F401, E402 (compatibility export)
from bamboo_ta.strategy import IndicatorPipeline, bind_indicator_inputs  # noqa: E402
from bamboo_ta.testing import public_indicators, validate_indicator_result  # noqa: E402


BASELINE_PATH = ROOT / "tests" / "baselines" / "indicator_baselines.json.gz"
MANIFEST_PATH = ROOT / "tests" / "baselines" / "indicator_baseline_manifest.json"
ATR_INVENTORY_PATH = ROOT / "documentation" / "atr_variants.md"
SCHEMA_VERSION = 1
TOLERANCE = PROFILES["regression"].atol
ROWS = 1200

SERIES_SOURCES = {
    "open": "open",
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
    "series": "close",
    "series1": "close",
    "series2": "slow_close",
    "fast": "close",
    "slow": "slow_close",
    "trend": "trend",
    "trend_series": "trend",
    "signal": "trend",
    "time": "timestamp_series",
    "volume": "volume",
    "volume_series": "volume",
    "atr": "atr_14",
}

DATAFRAME_SOURCES = {
    "df": "synthetic_ohlcv",
    "data": "synthetic_ohlcv",
    "dataframe": "synthetic_ohlcv",
}

DATED_DATAFRAME_INDICATORS = {
    "compounded_annual_growth_rate",
    "filter_by_dates",
    "month_to_date",
    "quarter_to_date",
    "year_to_date",
}

ARRAY_SOURCES = {
    "bigger": "close_array",
    "shorter": "shorter_close_array",
    "consecutive_diff": "close_diff_array",
    "maj_qual": "major_quality_array",
    "min_qual": "minor_quality_array",
}

REQUIRED_VALUES = {
    "maj_len": 20,
    "min_len": 10,
    "start_time": 0,
    "column": "close",
    "column_a": "close",
    "column_b": "indicator_col",
    "indicator_col": "indicator_col",
    "src": "close",
    "source": "hlc3",
    "period": 20,
}

INTERFACE_EXCLUSIONS = {
    "btc_macro_bull_bear_cycles": (
        "current accessor/pipeline DatetimeIndex path is not compatible with "
        "the indicator's optional time coercion; direct baseline supplies an "
        "explicit deterministic timestamp Series"
    ),
}


@dataclass(frozen=True)
class CallPlan:
    """A deterministic invocation and its review metadata."""

    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    input_bindings: dict[str, str]
    parameters: dict[str, Any]
    interface_bindable: bool
    interface_skip_reason: str | None

    @property
    def additional_markets(self) -> dict[str, Any]:
        """Only non-OHLCV inputs must be passed explicitly on frame routes."""
        return {
            key: self.kwargs[key]
            for key in self.input_bindings
            if key in {"benchmark", "universe", "universe_volume"}
        }


def deterministic_ohlcv(rows: int = ROWS) -> pd.DataFrame:
    """Return fixed synthetic daily OHLCV data with nontrivial price movement."""
    index = pd.date_range("2017-01-01", periods=rows, freq="D", name="date")
    phase = np.arange(rows, dtype=float)
    close = pd.Series(
        100.0 + phase * 0.035 + np.sin(phase / 5.0) * 3.0 + np.cos(phase / 17.0) * 1.2,
        index=index,
        name="close",
    )
    open_ = close.shift(1).fillna(close.iloc[0] - 0.25)
    open_ = open_ + np.sin(phase / 9.0) * 0.15
    high = np.maximum(open_.to_numpy(), close.to_numpy()) + 1.25 + (phase % 7) * 0.03
    low = np.minimum(open_.to_numpy(), close.to_numpy()) - 1.15 - (phase % 5) * 0.025
    volume = 1000.0 + (phase % 37) * 23.0 + np.sin(phase / 13.0) * 40.0
    return pd.DataFrame(
        {
            "open": open_.to_numpy(dtype=float),
            "high": high,
            "low": low,
            "close": close.to_numpy(dtype=float),
            "volume": volume,
        },
        index=index,
    )


def _contains_type(annotation: Any, expected: type[Any]) -> bool:
    if annotation is expected:
        return True
    origin = get_origin(annotation)
    return origin in (types.UnionType, Union) and any(
        _contains_type(item, expected) for item in get_args(annotation)
    )


def _resolved_annotations(function: Any) -> dict[str, Any]:
    try:
        return get_type_hints(function)
    except (NameError, TypeError):
        return {}


def _input_context(frame: pd.DataFrame) -> dict[str, Any]:
    trend = (frame["close"] > frame["close"].shift()).fillna(False).astype(int)
    slow_close = frame["close"].rolling(8).mean().fillna(frame["close"])
    close_diff = frame["close"].diff().fillna(0.0)
    atr = (frame["high"] - frame["low"]).abs().rolling(14).mean()
    atr = atr.fillna(atr.expanding().mean()).fillna(0.0)

    dated = frame.copy(deep=True)
    dated.insert(0, "date", frame.index)
    synthetic = dated.reset_index(drop=True)
    alternating = np.arange(len(frame)) % 2 == 0
    for target in (synthetic, dated):
        target["signal"] = np.where(alternating, "buy", "sell")
        target["trade_signal"] = np.where(alternating, "long_trade", "short_trade")
        target["atr"] = atr.to_numpy()
        target["atr_14"] = atr.to_numpy()
        target["indicator_col"] = frame["close"].rolling(5).mean().fillna(frame["close"]).to_numpy()

    return {
        "open": frame["open"].copy(),
        "high": frame["high"].copy(),
        "low": frame["low"].copy(),
        "close": frame["close"].copy(),
        "volume": frame["volume"].copy(),
        "slow_close": slow_close,
        "trend": trend,
        "timestamp_series": pd.Series(frame.index, index=frame.index, name="time"),
        "atr_14": atr,
        "synthetic_ohlcv": synthetic,
        "dated_ohlcv": dated,
        "close_array": frame["close"].to_numpy(copy=True),
        "shorter_close_array": frame["close"].iloc[5:].to_numpy(copy=True),
        "close_diff_array": close_diff.to_numpy(copy=True),
        "major_quality_array": np.full(len(frame), 6.0),
        "minor_quality_array": np.full(len(frame), 5.0),
    }


def _parameter_json(value: Any) -> Any:
    """Encode parameter metadata without embedding input arrays or Series."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, (float, np.floating)):
        if math.isnan(float(value)):
            return {"special": "nan"}
        if math.isinf(float(value)):
            return {"special": "inf" if value > 0 else "-inf"}
        return float(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return {"timestamp": pd.Timestamp(value).isoformat()}
    if isinstance(value, (list, tuple)):
        return [_parameter_json(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _parameter_json(item) for key, item in value.items()}
    return {"repr": repr(value), "type": type(value).__name__}


def canonical_signature(function: Any) -> str:
    """Return an interpreter- and pandas-version-stable public signature."""
    signature = str(inspect.signature(function))
    return (
        signature.replace("pandas.core.series.Series", "pandas.Series")
        .replace("pandas.core.frame.DataFrame", "pandas.DataFrame")
        .replace("Union[str, List[str]]", "str | List[str]")
    )


def build_call_plan(function: Any, frame: pd.DataFrame) -> CallPlan:
    """Resolve one deterministic call while preserving normal OHLCV binding."""
    signature = inspect.signature(function)
    annotations = _resolved_annotations(function)
    context = _input_context(frame)
    series_parameters = [
        parameter
        for parameter in signature.parameters.values()
        if _contains_type(annotations.get(parameter.name, parameter.annotation), pd.Series)
    ]

    interface_bindable = False
    interface_skip_reason: str | None = None
    if function.__name__ in INTERFACE_EXCLUSIONS:
        kwargs = {}
        interface_skip_reason = INTERFACE_EXCLUSIONS[function.__name__]
    else:
        try:
            from bamboo_ta.testing import sample_market_inputs

            markets = sample_market_inputs(function, frame)
            bound = bind_indicator_inputs(function, frame, params=markets)
            if series_parameters or markets:
                interface_bindable = True
                kwargs = bound
            else:
                kwargs = {}
                interface_skip_reason = "no OHLCV Series parameters"
        except ValueError as exc:
            kwargs = {}
            interface_skip_reason = str(exc)

    args: list[Any] = []
    input_bindings: dict[str, str] = {}

    if interface_bindable:
        for name, value in kwargs.items():
            if isinstance(value, pd.Series) or name in markets:
                source = SERIES_SOURCES.get(name, name)
                input_bindings[name] = source
    else:
        kwargs = {}
        for parameter in signature.parameters.values():
            if parameter.kind in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            ):
                continue
            annotation = annotations.get(parameter.name, parameter.annotation)
            source_name: str | None = None
            value: Any = None
            resolved = False

            if _contains_type(annotation, pd.Series):
                source_name = SERIES_SOURCES.get(parameter.name, "close")
                value = context[source_name]
                resolved = True
            elif _contains_type(annotation, pd.DataFrame):
                source_name = (
                    "dated_ohlcv"
                    if function.__name__ in DATED_DATAFRAME_INDICATORS
                    else DATAFRAME_SOURCES.get(parameter.name, "synthetic_ohlcv")
                )
                value = context[source_name].copy(deep=True)
                resolved = True
            elif _contains_type(annotation, np.ndarray):
                source_name = ARRAY_SOURCES.get(parameter.name, "close_diff_array")
                value = context[source_name].copy()
                resolved = True
            elif parameter.default is inspect.Parameter.empty:
                if parameter.name == "start":
                    value = float(frame["close"].iloc[0])
                elif parameter.name == "end":
                    value = float(frame["close"].iloc[-1])
                elif parameter.name == "end_time":
                    value = len(frame)
                elif parameter.name == "trade_time":
                    value = len(frame) // 2
                elif parameter.name == "value":
                    value = float(frame["close"].median())
                elif parameter.name == "dates":
                    value = [frame.index[0], frame.index[-1]]
                elif parameter.name in REQUIRED_VALUES:
                    value = REQUIRED_VALUES[parameter.name]
                else:
                    raise ValueError(
                        f"Cannot determine required baseline input for "
                        f"{function.__name__}.{parameter.name}"
                    )
                source_name = f"deterministic_{parameter.name}"
                resolved = True

            if resolved:
                input_bindings[parameter.name] = source_name or parameter.name
                if parameter.kind is inspect.Parameter.POSITIONAL_ONLY:
                    args.append(value)
                else:
                    kwargs[parameter.name] = value

    signature.bind(*args, **kwargs)

    parameters: dict[str, Any] = {}
    for parameter in signature.parameters.values():
        if (
            parameter.kind
            in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            )
            or parameter.name in input_bindings
        ):
            continue
        if parameter.name in kwargs:
            value = kwargs[parameter.name]
            explicit = True
        elif parameter.default is not inspect.Parameter.empty:
            value = parameter.default
            explicit = False
        else:
            continue
        parameters[parameter.name] = {
            "value": _parameter_json(value),
            "explicit": explicit,
        }

    return CallPlan(
        args=tuple(args),
        kwargs=kwargs,
        input_bindings=input_bindings,
        parameters=parameters,
        interface_bindable=interface_bindable,
        interface_skip_reason=interface_skip_reason,
    )


def _encode_scalar(value: Any) -> dict[str, Any]:
    if value is None or value is pd.NA:
        return {"type": "none"}
    if isinstance(value, (bool, np.bool_)):
        return {"type": "bool", "value": bool(value)}
    if isinstance(value, (int, np.integer)):
        return {"type": "int", "value": int(value)}
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if math.isnan(number):
            return {"type": "float", "special": "nan"}
        if math.isinf(number):
            return {
                "type": "float",
                "special": "inf" if number > 0 else "-inf",
            }
        return {"type": "float", "value": number}
    if isinstance(value, (complex, np.complexfloating)):
        number = complex(value)
        return {
            "type": "complex",
            "real": _encode_scalar(number.real),
            "imag": _encode_scalar(number.imag),
        }
    if isinstance(value, str):
        return {"type": "str", "value": value}
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        timestamp = pd.Timestamp(value)
        if pd.isna(timestamp):
            return {"type": "timestamp", "special": "nat"}
        return {"type": "timestamp", "value": timestamp.isoformat()}
    if isinstance(value, (pd.Timedelta, np.timedelta64)):
        delta = pd.Timedelta(value)
        if pd.isna(delta):
            return {"type": "timedelta", "special": "nat"}
        return {"type": "timedelta", "value_ns": int(delta.value)}
    if isinstance(value, tuple):
        return {"type": "tuple", "items": [_encode_scalar(item) for item in value]}
    return {"type": "repr", "class": type(value).__name__, "value": repr(value)}


def _encode_index(index: pd.Index) -> dict[str, Any]:
    data = {
        "class": type(index).__name__,
        "name": _encode_scalar(index.name),
        "values": [_encode_scalar(value) for value in index.tolist()],
    }
    if isinstance(index, pd.DatetimeIndex):
        data["timezone"] = str(index.tz) if index.tz is not None else None
    return data


def encode_result(value: Any) -> dict[str, Any]:
    """Encode supported results as portable deterministic JSON data."""
    if isinstance(value, pd.Series):
        return {
            "kind": "series",
            "name": _encode_scalar(value.name),
            "dtype": str(value.dtype),
            "index": _encode_index(value.index),
            "values": [_encode_scalar(item) for item in value.tolist()],
        }
    if isinstance(value, pd.DataFrame):
        return {
            "kind": "dataframe",
            "columns": [_encode_scalar(column) for column in value.columns.tolist()],
            "dtypes": [str(dtype) for dtype in value.dtypes],
            "index": _encode_index(value.index),
            "values": [
                [_encode_scalar(item) for item in row]
                for row in value.itertuples(index=False, name=None)
            ],
        }
    if isinstance(value, np.ndarray):
        flat = value.reshape(-1).tolist()
        return {
            "kind": "ndarray",
            "dtype": str(value.dtype),
            "shape": list(value.shape),
            "values": [_encode_scalar(item) for item in flat],
        }
    if isinstance(value, tuple):
        return {
            "kind": "tuple",
            "items": [encode_result(item) for item in value],
        }
    if isinstance(value, (int, float, complex, np.number, bool, str)) or value is None:
        return {"kind": "scalar", "value": _encode_scalar(value)}
    raise TypeError(f"Unsupported baseline result type: {type(value).__name__}")


def _leading_nan_count(values: list[dict[str, Any]]) -> int:
    count = 0
    for value in values:
        if value.get("type") == "float" and value.get("special") == "nan":
            count += 1
        else:
            break
    return count


def result_contract(encoded: dict[str, Any]) -> dict[str, Any]:
    kind = encoded["kind"]
    if kind == "series":
        values = encoded["values"]
        return {
            "kind": kind,
            "name": encoded["name"],
            "dtype": encoded["dtype"],
            "rows": len(values),
            "leading_nan_count": _leading_nan_count(values),
            "nan_count": sum(
                value.get("type") == "float" and value.get("special") == "nan" for value in values
            ),
        }
    if kind == "dataframe":
        columns = encoded["columns"]
        rows = encoded["values"]
        by_column = list(zip(*rows)) if rows else [[] for _ in columns]
        return {
            "kind": kind,
            "columns": columns,
            "dtypes": encoded["dtypes"],
            "rows": len(rows),
            "warmup": [
                {
                    "column": column,
                    "leading_nan_count": _leading_nan_count(list(values)),
                    "nan_count": sum(
                        value.get("type") == "float" and value.get("special") == "nan"
                        for value in values
                    ),
                }
                for column, values in zip(columns, by_column)
            ],
        }
    if kind == "ndarray":
        return {
            "kind": kind,
            "dtype": encoded["dtype"],
            "shape": encoded["shape"],
            "nan_count": sum(
                value.get("type") == "float" and value.get("special") == "nan"
                for value in encoded["values"]
            ),
        }
    if kind == "tuple":
        return {
            "kind": kind,
            "items": [result_contract(item) for item in encoded["items"]],
        }
    return {"kind": kind, "value_type": encoded["value"]["type"]}


def _canonical_json(value: Any, *, pretty: bool = False) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        indent=2 if pretty else None,
        separators=None if pretty else (",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def result_digest(encoded: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(encoded)).hexdigest()


def _sources(function: Any) -> list[str]:
    docstring = inspect.getdoc(function) or ""
    return sorted(set(re.findall(r"https?://[^\s)>`]+", docstring)))


def _atr_inventory() -> tuple[dict[str, dict[str, str]], str]:
    text = ATR_INVENTORY_PATH.read_text(encoding="utf-8")
    inventory: dict[str, dict[str, str]] = {}
    current_section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            current_section = line[3:].strip()
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        match = re.search(r"`([^`]+?\.py)(?:::[^`]*)?`", cells[0])
        if match:
            inventory[match.group(1)] = {
                "section": current_section,
                "behavior": cells[1] if len(cells) > 1 else "",
                "source_intent": cells[2] if len(cells) > 2 else "",
            }
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return inventory, digest


def provenance(function: Any, atr_inventory: dict[str, dict[str, str]]) -> dict[str, Any]:
    module_path = function.__module__.removeprefix("bamboo_ta.").replace(".", "/") + ".py"
    sources = _sources(function)
    docstring = inspect.getdoc(function) or ""
    atr_entry = atr_inventory.get(module_path)
    combined = " ".join(sources) + " " + docstring[:1500]
    if "tradingview.com" in combined.lower() or "pine script" in combined.lower():
        classification = "tradingview_pinescript"
    elif "ta-lib" in combined.lower() or "talib" in combined.lower():
        classification = "talib"
    elif sources:
        classification = "named_reference"
    else:
        classification = "frozen_bamboo_ta_compatibility"
    return {
        "classification": classification,
        "sources": sources,
        "atr_variant": atr_entry,
    }


def _call(function: Any, plan: CallPlan) -> Any:
    with warnings.catch_warnings(), redirect_stdout(StringIO()):
        warnings.simplefilter("ignore")
        result = function(*plan.args, **plan.kwargs)
    return validate_indicator_result(function, result)


def _compare_scalar(expected: dict[str, Any], actual: Any, path: str, tolerance: float) -> None:
    encoded = _encode_scalar(actual)
    if expected.get("type") == "float" and "value" in expected:
        if encoded.get("type") not in {"float", "int"} or "value" not in encoded:
            raise AssertionError(f"{path}: expected finite numeric value, got {encoded}")
        delta = abs(float(expected["value"]) - float(encoded["value"]))
        if delta > tolerance:
            raise AssertionError(
                f"{path}: value differs by {delta:.12g}; expected "
                f"{expected['value']!r}, got {encoded['value']!r}"
            )
        return
    if expected != encoded:
        raise AssertionError(f"{path}: expected {expected!r}, got {encoded!r}")


def _compare_index(expected: dict[str, Any], actual: pd.Index, path: str, tolerance: float) -> None:
    if expected["class"] != type(actual).__name__:
        raise AssertionError(
            f"{path}: index class expected {expected['class']}, got {type(actual).__name__}"
        )
    _compare_scalar(expected["name"], actual.name, f"{path}.name", tolerance)
    if expected.get("timezone") != (
        str(actual.tz) if isinstance(actual, pd.DatetimeIndex) and actual.tz is not None else None
    ):
        raise AssertionError(f"{path}: timezone differs")
    values = actual.tolist()
    if len(expected["values"]) != len(values):
        raise AssertionError(
            f"{path}: length expected {len(expected['values'])}, got {len(values)}"
        )
    for position, (expected_value, actual_value) in enumerate(zip(expected["values"], values)):
        _compare_scalar(expected_value, actual_value, f"{path}[{position}]", tolerance)


def compare_result(
    expected: dict[str, Any],
    actual: Any,
    *,
    path: str,
    tolerance: float = TOLERANCE,
) -> None:
    """Compare values, NaNs, index metadata, names, and columns."""
    kind = expected["kind"]
    if kind == "series":
        if not isinstance(actual, pd.Series):
            raise AssertionError(f"{path}: expected Series, got {type(actual).__name__}")
        _compare_scalar(expected["name"], actual.name, f"{path}.name", tolerance)
        _compare_index(expected["index"], actual.index, f"{path}.index", tolerance)
        values = actual.tolist()
        if len(expected["values"]) != len(values):
            raise AssertionError(f"{path}: Series length differs")
        for position, (expected_value, actual_value) in enumerate(zip(expected["values"], values)):
            _compare_scalar(expected_value, actual_value, f"{path}[{position}]", tolerance)
        return
    if kind == "dataframe":
        if not isinstance(actual, pd.DataFrame):
            raise AssertionError(f"{path}: expected DataFrame, got {type(actual).__name__}")
        columns = actual.columns.tolist()
        if len(expected["columns"]) != len(columns):
            raise AssertionError(f"{path}: DataFrame column count differs")
        for position, (expected_column, actual_column) in enumerate(
            zip(expected["columns"], columns)
        ):
            _compare_scalar(
                expected_column, actual_column, f"{path}.columns[{position}]", tolerance
            )
        _compare_index(expected["index"], actual.index, f"{path}.index", tolerance)
        rows = list(actual.itertuples(index=False, name=None))
        if len(expected["values"]) != len(rows):
            raise AssertionError(f"{path}: DataFrame row count differs")
        for row_number, (expected_row, actual_row) in enumerate(zip(expected["values"], rows)):
            for column_number, (expected_value, actual_value) in enumerate(
                zip(expected_row, actual_row)
            ):
                _compare_scalar(
                    expected_value,
                    actual_value,
                    f"{path}[{row_number},{column_number}]",
                    tolerance,
                )
        return
    if kind == "ndarray":
        if not isinstance(actual, np.ndarray):
            raise AssertionError(f"{path}: expected ndarray, got {type(actual).__name__}")
        if expected["shape"] != list(actual.shape):
            raise AssertionError(
                f"{path}: shape expected {expected['shape']}, got {list(actual.shape)}"
            )
        for position, (expected_value, actual_value) in enumerate(
            zip(expected["values"], actual.reshape(-1).tolist())
        ):
            _compare_scalar(expected_value, actual_value, f"{path}[{position}]", tolerance)
        return
    if kind == "tuple":
        if not isinstance(actual, tuple) or len(expected["items"]) != len(actual):
            raise AssertionError(f"{path}: tuple contract differs")
        for position, (expected_item, actual_item) in enumerate(zip(expected["items"], actual)):
            compare_result(
                expected_item,
                actual_item,
                path=f"{path}.item[{position}]",
                tolerance=tolerance,
            )
        return
    if kind == "scalar":
        _compare_scalar(expected["value"], actual, path, tolerance)
        return
    raise AssertionError(f"{path}: unsupported expected kind {kind!r}")


def _interface_status(
    name: str,
    function: Any,
    frame: pd.DataFrame,
    plan: CallPlan,
    direct: Any,
) -> dict[str, dict[str, str]]:
    if not plan.interface_bindable:
        reason = plan.interface_skip_reason or "not OHLCV-bindable"
        return {
            "accessor": {"status": "skipped", "reason": reason},
            "pipeline": {"status": "skipped", "reason": reason},
        }

    statuses: dict[str, dict[str, str]] = {}
    try:
        accessor = frame.copy(deep=True).bta._call_indicator(name, **plan.additional_markets)
        compare_result(encode_result(direct), accessor, path=f"{name}.accessor")
    except Exception as exc:
        statuses["accessor"] = {
            "status": "skipped",
            "reason": f"{type(exc).__name__}: {exc}",
        }
    else:
        statuses["accessor"] = {"status": "covered", "reason": ""}

    try:
        pipeline = IndicatorPipeline(f"baseline-{name}").add(name, **plan.additional_markets)
        pipeline.run(frame.copy(deep=True), show_progress=False)
        pipeline_result = pipeline.get_result(name)
        compare_result(encode_result(direct), pipeline_result, path=f"{name}.pipeline")
    except Exception as exc:
        statuses["pipeline"] = {
            "status": "skipped",
            "reason": f"{type(exc).__name__}: {exc}",
        }
    else:
        statuses["pipeline"] = {"status": "covered", "reason": ""}
    return statuses


def build_baselines() -> tuple[dict[str, Any], dict[str, Any]]:
    """Calculate the complete corpus and human-reviewable manifest."""
    frame = deterministic_ohlcv()
    indicators = public_indicators()
    atr_inventory, atr_digest = _atr_inventory()
    input_encoded = encode_result(frame)
    corpus_indicators: dict[str, Any] = {}
    manifest_indicators: dict[str, Any] = {}

    for position, (name, function) in enumerate(indicators.items(), start=1):
        print(f"[{position}/{len(indicators)}] {name}")
        plan = build_call_plan(function, frame)
        direct = _call(function, plan)
        encoded = encode_result(direct)
        interfaces = _interface_status(name, function, frame, plan, direct)
        entry_provenance = provenance(function, atr_inventory)
        corpus_indicators[name] = {"method": "default_signature", "result": encoded}
        manifest_indicators[name] = {
            "module": function.__module__,
            "signature": canonical_signature(function),
            "method": "default_signature",
            "input_bindings": dict(sorted(plan.input_bindings.items())),
            "parameters": dict(sorted(plan.parameters.items())),
            "provenance": entry_provenance,
            "interfaces": interfaces,
            "result_contract": result_contract(encoded),
            "result_sha256": result_digest(encoded),
            "tolerance": TOLERANCE,
        }

    corpus = {
        "schema_version": SCHEMA_VERSION,
        "tolerance": TOLERANCE,
        "input": {
            "generator": "indicator_baselines.deterministic_ohlcv",
            "rows": len(frame),
            "sha256": result_digest(input_encoded),
        },
        "indicators": corpus_indicators,
    }
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "purpose": "Authoritative formula-preserving Bamboo-TA calculation baselines",
        "regeneration": "python tools/indicator_baselines.py generate --review --output <archive> --manifest-output <manifest>",
        "tolerance": TOLERANCE,
        "input": corpus["input"],
        "atr_inventory": {
            "path": str(ATR_INVENTORY_PATH.relative_to(ROOT)),
            "sha256": atr_digest,
            "recorded_modules": len(atr_inventory),
        },
        "indicators": manifest_indicators,
    }
    return corpus, manifest


def _write_gzip_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = _canonical_json(value)
    buffer = BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as compressed:
        compressed.write(payload)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(buffer.getvalue())
    temporary.replace(path)


def _write_pretty_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(_canonical_json(value, pretty=True) + b"\n")
    temporary.replace(path)


def write_baselines(
    output: Path,
    manifest_output: Path,
    *,
    review: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate review artifacts; refuse all writes without explicit review mode."""
    if not review:
        raise PermissionError("baseline generation requires the explicit --review flag")
    corpus, manifest = build_baselines()
    _write_gzip_json(output, corpus)
    _write_pretty_json(manifest_output, manifest)
    return corpus, manifest


def load_baselines(
    baseline_path: Path = BASELINE_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> tuple[dict[str, Any], dict[str, Any]]:
    with gzip.open(baseline_path, "rt", encoding="utf-8") as handle:
        corpus = json.load(handle)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return corpus, manifest


def diff_baseline_documents(
    reference_corpus: dict[str, Any],
    reference_manifest: dict[str, Any],
    candidate_corpus: dict[str, Any],
    candidate_manifest: dict[str, Any],
) -> dict[str, Any]:
    """Describe exact candidate changes without modifying either baseline pair."""

    def changed_fields(reference: dict[str, Any], candidate: dict[str, Any]) -> list[str]:
        return sorted(
            key
            for key in set(reference) | set(candidate)
            if reference.get(key) != candidate.get(key)
        )

    corpus_top_level = changed_fields(
        {key: value for key, value in reference_corpus.items() if key != "indicators"},
        {key: value for key, value in candidate_corpus.items() if key != "indicators"},
    )
    manifest_top_level = changed_fields(
        {key: value for key, value in reference_manifest.items() if key != "indicators"},
        {key: value for key, value in candidate_manifest.items() if key != "indicators"},
    )

    reference_names = set(reference_corpus.get("indicators", {})) | set(
        reference_manifest.get("indicators", {})
    )
    candidate_names = set(candidate_corpus.get("indicators", {})) | set(
        candidate_manifest.get("indicators", {})
    )
    added = sorted(candidate_names - reference_names)
    removed = sorted(reference_names - candidate_names)
    indicators: dict[str, dict[str, list[str]]] = {}
    for name in sorted(reference_names & candidate_names):
        corpus_fields = changed_fields(
            reference_corpus.get("indicators", {}).get(name, {}),
            candidate_corpus.get("indicators", {}).get(name, {}),
        )
        manifest_fields = changed_fields(
            reference_manifest.get("indicators", {}).get(name, {}),
            candidate_manifest.get("indicators", {}).get(name, {}),
        )
        if corpus_fields or manifest_fields:
            indicators[name] = {
                "corpus_fields": corpus_fields,
                "manifest_fields": manifest_fields,
            }

    return {
        "top_level_changes": {
            "corpus": corpus_top_level,
            "manifest": manifest_top_level,
        },
        "added_indicators": added,
        "removed_indicators": removed,
        "indicators": indicators,
        "changed_indicators": sorted(set(added) | set(removed) | set(indicators)),
    }


def validate_expected_diff(
    report: dict[str, Any],
    expected_changed: Sequence[str],
    expected_added: Sequence[str] = (),
) -> tuple[bool, str]:
    """Accept only exact sets of intentionally changed and newly added indicators."""
    expected_changes = set(expected_changed)
    expected_additions = set(expected_added)
    actual_changes = set(report["indicators"])
    actual_additions = set(report["added_indicators"])
    top_level = report["top_level_changes"]
    structural = bool(top_level["corpus"] or top_level["manifest"] or report["removed_indicators"])
    if not actual_changes and not actual_additions and not structural:
        expected = sorted(expected_changes | expected_additions)
        if expected:
            return False, f"expected changes were not found: {expected}"
        return True, "candidate matches the authoritative baseline exactly"
    if structural:
        return False, "candidate contains top-level or removed-indicator changes"
    if actual_changes != expected_changes or actual_additions != expected_additions:
        return False, (
            "candidate indicator sets differ: "
            f"expected_changed={sorted(expected_changes)}, "
            f"actual_changed={sorted(actual_changes)}, "
            f"expected_added={sorted(expected_additions)}, "
            f"actual_added={sorted(actual_additions)}"
        )
    return True, (
        f"candidate changes exactly {sorted(actual_changes)} and adds exactly "
        f"{sorted(actual_additions)}"
    )


def print_diff_report(report: dict[str, Any]) -> None:
    """Print a compact human-reviewable summary of a baseline candidate diff."""
    top_level = report["top_level_changes"]
    print(f"Top-level corpus fields: {top_level['corpus'] or 'none'}")
    print(f"Top-level manifest fields: {top_level['manifest'] or 'none'}")
    print(f"Added indicators: {report['added_indicators'] or 'none'}")
    print(f"Removed indicators: {report['removed_indicators'] or 'none'}")
    if not report["indicators"]:
        print("Changed indicator fields: none")
        return
    print("Changed indicator fields:")
    for name, changes in report["indicators"].items():
        print(
            f"  {name}: corpus={changes['corpus_fields'] or 'none'}, "
            f"manifest={changes['manifest_fields'] or 'none'}"
        )


def _check_hashes(reference: dict[str, str], current: dict[str, str]) -> None:
    """Require exact output identity in addition to the numeric baseline checks."""
    changed = sorted(
        key
        for key in reference.keys() | current.keys()
        if key not in reference or key not in current or reference[key] != current[key]
    )
    if changed:
        raise AssertionError(
            "Numeric baselines passed but exact hashes differ or are missing: " + ", ".join(changed)
        )


def compare_baselines(
    baseline_path: Path = BASELINE_PATH,
    manifest_path: Path = MANIFEST_PATH,
    *,
    write_hashes: Path | None = None,
    check_hashes: Path | None = None,
) -> dict[str, int]:
    """Compare all public indicators without modifying baseline artifacts."""
    corpus, manifest = load_baselines(baseline_path, manifest_path)
    if corpus["schema_version"] != SCHEMA_VERSION or manifest["schema_version"] != SCHEMA_VERSION:
        raise AssertionError("unsupported indicator baseline schema version")
    if corpus["input"] != manifest["input"]:
        raise AssertionError("baseline input metadata differs from the review manifest")

    indicators = public_indicators()
    expected_names = set(corpus["indicators"])
    manifest_names = set(manifest["indicators"])
    current_names = set(indicators)
    if expected_names != current_names or manifest_names != current_names:
        raise AssertionError(
            "indicator registry differs from baselines: "
            f"missing={sorted(current_names - expected_names)}, "
            f"removed={sorted(expected_names - current_names)}, "
            f"manifest_delta={sorted(expected_names ^ manifest_names)}"
        )

    frame = deterministic_ohlcv()
    if result_digest(encode_result(frame)) != corpus["input"]["sha256"]:
        raise AssertionError("deterministic OHLCV generator differs from baseline input")
    atr_inventory, atr_digest = _atr_inventory()
    if atr_digest != manifest["atr_inventory"]["sha256"]:
        raise AssertionError(
            "ATR inventory differs from the reviewed baseline manifest; regenerate only after review"
        )

    hashes: dict[str, str] = {}

    def verify(expected: dict[str, Any], result: Any, path: str) -> None:
        compare_result(expected, result, path=path)
        if write_hashes is not None or check_hashes is not None:
            hashes[path] = result_digest(encode_result(result))

    direct_count = 0
    accessor_count = 0
    pipeline_count = 0
    failures: list[str] = []
    for name, function in indicators.items():
        try:
            plan = build_call_plan(function, frame)
            direct = _call(function, plan)
            expected = corpus["indicators"][name]["result"]
            reviewed = manifest["indicators"][name]
            current_provenance = provenance(function, atr_inventory)
            current_metadata = {
                "signature": canonical_signature(function),
                "input_bindings": dict(sorted(plan.input_bindings.items())),
                "parameters": dict(sorted(plan.parameters.items())),
                "provenance": current_provenance,
            }
            for field, current_value in current_metadata.items():
                if reviewed[field] != current_value:
                    raise AssertionError(
                        f"{name}.default_signature: reviewed {field} differs; "
                        "regenerate only after explicit review"
                    )
            if result_digest(expected) != reviewed["result_sha256"]:
                raise AssertionError(
                    f"{name}.default_signature: value corpus digest differs from manifest"
                )
            if result_contract(expected) != reviewed["result_contract"]:
                raise AssertionError(
                    f"{name}.default_signature: result contract differs from manifest"
                )
            verify(expected, direct, path=f"{name}.default_signature")
            direct_count += 1

            interfaces = reviewed["interfaces"]
            if interfaces["accessor"]["status"] == "covered":
                accessor = frame.copy(deep=True).bta._call_indicator(
                    name, **plan.additional_markets
                )
                verify(expected, accessor, path=f"{name}.accessor")
                accessor_count += 1
            elif not interfaces["accessor"].get("reason"):
                raise AssertionError(f"{name}.accessor skip has no reviewed reason")

            if interfaces["pipeline"]["status"] == "covered":
                pipeline = IndicatorPipeline(f"baseline-{name}").add(
                    name, **plan.additional_markets
                )
                pipeline.run(frame.copy(deep=True), show_progress=False)
                pipeline_result = pipeline.get_result(name)
                verify(expected, pipeline_result, path=f"{name}.pipeline")
                pipeline_count += 1
            elif not interfaces["pipeline"].get("reason"):
                raise AssertionError(f"{name}.pipeline skip has no reviewed reason")
        except Exception as exc:
            failures.append(f"{name}.default_signature: {type(exc).__name__}: {exc}")

    if failures:
        raise AssertionError("\n".join(failures))
    if check_hashes is not None:
        _check_hashes(json.loads(check_hashes.read_text(encoding="utf-8")), hashes)
    if write_hashes is not None:
        # Never overwrite an earlier run or either reviewed reference artifact.
        with write_hashes.open("xb") as output:
            output.write(_canonical_json(hashes, pretty=True) + b"\n")
    return {
        "direct": direct_count,
        "accessor": accessor_count,
        "pipeline": pipeline_count,
        "failures": 0,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate or compare authoritative Bamboo-TA calculation baselines."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    compare = subparsers.add_parser("compare", help="read-only baseline comparison")
    compare.add_argument(
        "--profile",
        choices=["regression"],
        default="regression",
        help="Authoritative comparisons always use regression",
    )
    compare.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    compare.add_argument("--manifest", type=Path, default=MANIFEST_PATH)

    hashes = compare.add_mutually_exclusive_group()
    hashes.add_argument(
        "--write-hashes", type=Path, help="save current output hashes to a new file"
    )
    hashes.add_argument(
        "--check-hashes", type=Path, help="also require exact hashes from an earlier run"
    )

    diff = subparsers.add_parser("diff", help="review a generated candidate without promoting it")
    diff.add_argument("--baseline", type=Path, default=BASELINE_PATH)
    diff.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    diff.add_argument("--candidate-baseline", type=Path, required=True)
    diff.add_argument("--candidate-manifest", type=Path, required=True)
    diff.add_argument(
        "--expect-changed",
        action="append",
        default=[],
        metavar="INDICATOR",
        help="indicator intentionally changed; repeat for multiple indicators",
    )
    diff.add_argument(
        "--expect-added",
        action="append",
        default=[],
        metavar="INDICATOR",
        help="indicator intentionally added; repeat for multiple indicators",
    )

    generate = subparsers.add_parser(
        "generate", help="generate explicitly reviewed baseline artifacts"
    )
    generate.add_argument(
        "--review",
        action="store_true",
        help="confirm that generated artifacts will be reviewed before commit",
    )
    generate.add_argument("--output", type=Path, required=True)
    generate.add_argument("--manifest-output", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "generate":
            corpus, manifest = write_baselines(
                args.output,
                args.manifest_output,
                review=args.review,
            )
            print(f"Generated {len(corpus['indicators'])} indicator baselines.")
            print(f"Value corpus: {args.output} ({args.output.stat().st_size} bytes)")
            print(f"Review manifest: {args.manifest_output}")
            covered_accessors = sum(
                entry["interfaces"]["accessor"]["status"] == "covered"
                for entry in manifest["indicators"].values()
            )
            covered_pipelines = sum(
                entry["interfaces"]["pipeline"]["status"] == "covered"
                for entry in manifest["indicators"].values()
            )
            print(
                f"Interface coverage: direct={len(corpus['indicators'])}, "
                f"accessor={covered_accessors}, pipeline={covered_pipelines}"
            )
            return 0

        if args.command == "diff":
            reference_corpus, reference_manifest = load_baselines(args.baseline, args.manifest)
            candidate_corpus, candidate_manifest = load_baselines(
                args.candidate_baseline, args.candidate_manifest
            )
            report = diff_baseline_documents(
                reference_corpus,
                reference_manifest,
                candidate_corpus,
                candidate_manifest,
            )
            print_diff_report(report)
            accepted, reason = validate_expected_diff(
                report, args.expect_changed, args.expect_added
            )
            stream = sys.stdout if accepted else sys.stderr
            print(
                f"Baseline candidate {'accepted' if accepted else 'rejected'}: {reason}",
                file=stream,
            )
            return 0 if accepted else 1

        summary = compare_baselines(
            args.baseline,
            args.manifest,
            write_hashes=args.write_hashes,
            check_hashes=args.check_hashes,
        )
        if args.write_hashes or args.check_hashes:
            action = "saved" if args.write_hashes else "matched"
            print(f"Output SHA-256 hashes {action}: {args.write_hashes or args.check_hashes}")
        print(
            "Baseline comparison passed: "
            f"direct={summary['direct']}, accessor={summary['accessor']}, "
            f"pipeline={summary['pipeline']}, failures={summary['failures']}"
        )
        return 0
    except Exception as exc:
        print(f"BASELINE FAILURE: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
