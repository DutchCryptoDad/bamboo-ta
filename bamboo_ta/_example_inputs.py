"""Shared deterministic example bindings for the browser and regression checks.

These fixtures are for demos. Never substitute them for real benchmark assets.
"""

from __future__ import annotations

import inspect
import math
import types
from dataclasses import dataclass
from typing import Any, Union, get_args, get_origin, get_type_hints

import numpy as np
import pandas as pd

from bamboo_ta.strategy import bind_indicator_inputs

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
    # Demo range proxy for inputs named atr and atr_14. It ignores previous-close gaps.
    mean_range = (frame["high"] - frame["low"]).abs().rolling(14).mean()
    mean_range = mean_range.fillna(mean_range.expanding().mean()).fillna(0.0)

    dated = frame.copy(deep=True)
    dated.insert(0, "date", frame.index)
    synthetic = dated.reset_index(drop=True)
    alternating = np.arange(len(frame)) % 2 == 0
    for target in (synthetic, dated):
        target["signal"] = np.where(alternating, "buy", "sell")
        target["trade_signal"] = np.where(alternating, "long_trade", "short_trade")
        target["atr"] = mean_range.to_numpy()
        target["atr_14"] = mean_range.to_numpy()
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
        "atr_14": mean_range,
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


def build_call_plan(function: Any, frame: pd.DataFrame) -> CallPlan:
    """Resolve one deterministic call while preserving normal OHLCV binding."""
    signature = inspect.signature(function)
    annotations = _resolved_annotations(function)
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
        context = _input_context(frame)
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
