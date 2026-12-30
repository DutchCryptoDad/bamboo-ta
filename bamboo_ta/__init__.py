"""
Bamboo-TA: Modern Series-First Technical Analysis Indicators

Highlights:
    - Closed-bar indicators and separate offline research tools
    - Series-first API for composable, memory-friendly calculations
    - Shared utilities (ATR/EMA/SMA/stdev, etc.) to ensure consistent math
    - `.bta` accessor plus a reusable IndicatorPipeline feature builder
    - AI-enhanced indicators, PineScript-inspired additions, trading-bot ready

Usage:
    import bamboo_ta as bta
    import pandas as pd

    df = pd.read_json('bamboo_ta/data/BTC_USDT-1d.json')
    df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']

    df['rsi'] = bta.relative_strength_index(df['close'], period=14)
    bands = bta.bollinger_bands(df['close'], length=20, std_dev=2.0)
    df = df.join(bands)

    df.bta.relative_strength_index(length=14, drift=5, append=True)
    pipeline = bta.IndicatorPipeline('momentum-features')
    pipeline.add('relative_strength_index', period=14)
    pipeline.add('simple_moving_average', length=20)
    result = pipeline.run(df)

Docs / Reference:
    - README.md (installation, quick start and documentation index)
    - AGENTS.md / documentation/indicator_development.md for repo instructions & development guide
    - documentation/Development-Tools.md (test commands)
    - documentation/indicator_baselines.md (how to compare against baselines)
"""

import inspect as _inspect
import sys as _sys

from .__version__ import __version__

__author__ = "DutchCryptoDad"

__all__ = [
    # Indicator pipeline (Strategy is a compatibility alias)
    "IndicatorPipeline",
    "Strategy",
    # Utilities
    "test_indicator",
    "utils",
]

# --------------------------------------------------------------
# Imports – indicator systems and namespace exposure
# --------------------------------------------------------------

from bamboo_ta.strategy import IndicatorPipeline, Strategy
from bamboo_ta import accessor as _accessor_module
from bamboo_ta import utils
from bamboo_ta import analytics, pine_studies, research as research

for _group in (analytics, pine_studies):
    __all__.extend(_group.__all__)
    globals().update({name: getattr(_group, name) for name in _group.__all__})

# Import candles indicators and re-export
from bamboo_ta import candles as _candles_module  # noqa: E402

if hasattr(_candles_module, "__all__"):
    __all__ += list(_candles_module.__all__)
    globals().update({name: getattr(_candles_module, name) for name in _candles_module.__all__})

# Import cycles indicators and re-export
from bamboo_ta import cycles as _cycles_module  # noqa: E402

if hasattr(_cycles_module, "__all__"):
    __all__ += list(_cycles_module.__all__)
    globals().update({name: getattr(_cycles_module, name) for name in _cycles_module.__all__})

# Import momentum indicators and re-export
from bamboo_ta import momentum as _momentum_module  # noqa: E402

if hasattr(_momentum_module, "__all__"):
    __all__ += list(_momentum_module.__all__)
    globals().update({name: getattr(_momentum_module, name) for name in _momentum_module.__all__})

# Import volume indicators and re-export
from bamboo_ta import volume as _volume_module  # noqa: E402

if hasattr(_volume_module, "__all__"):
    __all__ += list(_volume_module.__all__)
    globals().update({name: getattr(_volume_module, name) for name in _volume_module.__all__})

# Import volatility indicators and re-export
from bamboo_ta import volatility as _volatility_module  # noqa: E402

if hasattr(_volatility_module, "__all__"):
    __all__ += list(_volatility_module.__all__)
    globals().update(
        {name: getattr(_volatility_module, name) for name in _volatility_module.__all__}
    )

# Import trend indicators and re-export
from bamboo_ta import trend as _trend_module  # noqa: E402

if hasattr(_trend_module, "__all__"):
    __all__ += list(_trend_module.__all__)
    globals().update({name: getattr(_trend_module, name) for name in _trend_module.__all__})

# Import utility indicators and re-export
from bamboo_ta import utility as _utility_module  # noqa: E402

if hasattr(_utility_module, "__all__"):
    __all__ += list(_utility_module.__all__)
    globals().update({name: getattr(_utility_module, name) for name in _utility_module.__all__})

# --------------------------------------------------------------
# Test helper
# --------------------------------------------------------------


def test_indicator(indicator_func, timeframe="1d"):
    """Execute one indicator against bundled data and return its validated result.

    Calculation, input-resolution, and output-contract failures are printed and
    re-raised so callers can produce a reliable nonzero process exit.
    """
    import pandas as pd
    import numpy as np
    from pathlib import Path
    import inspect
    from typing import get_origin, get_args, Union
    import types

    test_file = Path(__file__).parent / "data" / f"BTC_USDT-{timeframe}.json"

    if not test_file.exists():
        raise FileNotFoundError(f"Test data not found: {test_file}")

    df = pd.read_json(test_file)
    df.columns = ["date", "open", "high", "low", "close", "volume"]
    if pd.api.types.is_numeric_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], unit="ms", errors="coerce")
    else:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    from bamboo_ta.testing import sample_market_inputs

    if indicator_func.__module__.startswith("bamboo_ta.analytics."):
        df.index = pd.DatetimeIndex(df["date"], name="timestamp")
    markets = sample_market_inputs(indicator_func, df)

    print(f"\nTesting: {indicator_func.__name__}")
    print(f"Data: {len(df)} rows, {timeframe} timeframe")
    print("-" * 60)

    try:
        trend_series = (df["close"] > df["close"].shift()).fillna(False).astype(int)
        synthetic_df = df.copy()
        dated_df = df.set_index("date", drop=False).copy()
        alt_mask = np.arange(len(df)) % 2 == 0
        synthetic_df["signal"] = np.where(alt_mask, "buy", "sell")
        synthetic_df["trade_signal"] = np.where(alt_mask, "long_trade", "short_trade")

        atr_series = (df["high"] - df["low"]).abs().rolling(14).mean()
        atr_series = atr_series.fillna(atr_series.expanding().mean()).fillna(0)
        synthetic_df["atr"] = atr_series
        synthetic_df["atr_14"] = atr_series
        synthetic_df["indicator_col"] = df["close"].rolling(5).mean().fillna(df["close"])

        base_series = df["close"]
        series_diff = base_series.diff().fillna(0)

        bigger_array = base_series.values
        shorter_array = base_series.iloc[5:].values if len(base_series) > 5 else base_series.values

        def _is_series_annotation(annotation) -> bool:
            if annotation is inspect._empty:
                return False
            if annotation is pd.Series:
                return True
            origin = get_origin(annotation)
            if origin in (types.UnionType, Union):
                return any(_is_series_annotation(arg) for arg in get_args(annotation))
            return False

        def _is_dataframe_annotation(annotation) -> bool:
            if annotation is inspect._empty:
                return False
            if annotation is pd.DataFrame:
                return True
            origin = get_origin(annotation)
            if origin in (types.UnionType, Union):
                return any(_is_dataframe_annotation(arg) for arg in get_args(annotation))
            return False

        def _is_array_annotation(annotation) -> bool:
            if annotation is inspect._empty:
                return False
            if annotation is np.ndarray:
                return True
            origin = get_origin(annotation)
            if origin in (types.UnionType, Union):
                return any(_is_array_annotation(arg) for arg in get_args(annotation))
            return False

        series_alias_map = {
            "open": df["open"],
            "open_": df["open"],
            "open_series": df["open"],
            "high": df["high"],
            "high_series": df["high"],
            "low": df["low"],
            "low_series": df["low"],
            "close": base_series,
            "close_series": base_series,
            "price": base_series,
            "price_series": base_series,
            "trend": trend_series,
            "trend_series": trend_series,
            "volume": df["volume"],
            "volume_series": df["volume"],
        }

        dataframe_alias_map = {
            "df": synthetic_df,
            "data": synthetic_df,
            "dataframe": synthetic_df,
        }

        array_alias_map = {
            "bigger": bigger_array,
            "shorter": shorter_array,
            "consecutive_diff": series_diff.values,
        }

        scalar_alias_map = {
            "maj_len": 20,
            "min_len": 10,
            "start": float(base_series.iloc[0]),
            "end": float(base_series.iloc[-1]),
            "start_time": 0,
            "end_time": len(df),
            "trade_time": len(df) // 2,
            "indicator_col": "indicator_col",
            "src": "close",
            "source": "hlc3",
            "period": 20,
            "column": "close",
            "column_a": "close",
            "column_b": "indicator_col",
            "dates": [dated_df.index[0], dated_df.index[-1]],
            "value": float(base_series.median()),
        }

        try:
            resolved_annotations = inspect.get_annotations(indicator_func, eval_str=True)
        except (NameError, TypeError):
            resolved_annotations = {}

        def _resolve_value(param):
            name = param.name
            if name in markets:
                return markets[name]
            if indicator_func.__module__.startswith(
                ("bamboo_ta.analytics.", "bamboo_ta.pine_studies.")
            ):
                return series_alias_map.get(name)
            annotation = resolved_annotations.get(name, param.annotation)
            if _is_series_annotation(annotation):
                return base_series
            if _is_dataframe_annotation(annotation):
                if indicator_func.__name__ in {
                    "filter_by_dates",
                    "month_to_date",
                    "quarter_to_date",
                    "year_to_date",
                }:
                    return dated_df
                return synthetic_df
            if _is_array_annotation(annotation):
                if name == "maj_qual":
                    return np.full(len(df), 6, dtype=float)
                if name == "min_qual":
                    return np.full(len(df), 5, dtype=float)
                return series_diff.values
            if name in series_alias_map:
                return series_alias_map[name]
            if name in dataframe_alias_map:
                return dataframe_alias_map[name]
            if name in array_alias_map:
                return array_alias_map[name]
            if name in scalar_alias_map:
                return scalar_alias_map[name]

            return None

        sig = inspect.signature(indicator_func)
        args: list = []
        kwargs: dict = {}
        missing: list[str] = []

        for param in sig.parameters.values():
            if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
                continue

            name = param.name
            value = _resolve_value(param)

            if value is not None:
                if param.kind == inspect.Parameter.POSITIONAL_ONLY:
                    args.append(value)
                else:
                    kwargs[name] = value
            elif param.default is inspect._empty:
                missing.append(name)

        if missing:
            missing_list = ", ".join(missing)
            raise ValueError(
                f"Cannot determine required inputs for {indicator_func.__name__}: {missing_list}"
            )

        input_summary = [type(value).__name__ for value in args]
        input_summary.extend(f"{name}={type(value).__name__}" for name, value in kwargs.items())
        print(f"Inputs: {', '.join(input_summary) if input_summary else '(none)'}")

        result = indicator_func(*args, **kwargs)

        from bamboo_ta.testing import validate_indicator_result

        validate_indicator_result(indicator_func, result)

        if isinstance(result, pd.Series):
            print("Result Type: Series")
            print(f"Result Name: {result.name}")
            print(f"Shape: {result.shape}")
            print(f"NaN count: {result.isna().sum()}")
            print("\nLast 5 values:")
            result_name = result.name or indicator_func.__name__
            result_display = pd.DataFrame(
                {"date": df["date"].reindex(result.index), result_name: result}
            ).tail()
            print(result_display.to_string(index=False))
        elif isinstance(result, pd.DataFrame):
            print("Result Type: DataFrame")
            print(f"Columns: {list(result.columns)}")
            print(f"Shape: {result.shape}")
            print("\nLast 5 values:")
            result_display = result.copy()
            if "date" not in result_display.columns:
                result_display.insert(0, "date", df["date"].reindex(result.index))
            print(result_display.tail().to_string(index=False))
        elif isinstance(result, tuple):
            print("Result Type: tuple")
            print(f"Shape: {len(result)} components")
            for position, component in enumerate(result, start=1):
                shape = getattr(component, "shape", "scalar")
                print(f"  Component {position}: {type(component).__name__} shape={shape}")
        elif isinstance(result, np.ndarray):
            print("Result Type: ndarray")
            print(f"Shape: {result.shape}")
        elif isinstance(result, (int, float, np.number)):
            print(f"Result Type: {type(result).__name__}")
            print(f"Value: {result}")
        else:
            raise TypeError(
                "Unsupported indicator output type: "
                f"{type(result).__name__}; expected Series, DataFrame, or a supported tuple"
            )

        print("\n✓ Test passed")
        return result

    except Exception as e:
        print(f"✗ Test failed: {type(e).__name__}: {e}")
        raise


# Public multi-Series functions reject mismatched observation indexes before
# pandas can silently align them. The wrapper never resets or changes valid data.
from bamboo_ta.testing import (  # noqa: E402
    has_multiple_series_parameters as _has_multiple_series_parameters,
    validate_series_alignment as _validate_series_alignment,
)

from bamboo_ta._options import (  # noqa: E402
    parameter_aliases as parameter_aliases,
    public_options as _public_options,
)

# Install the same keyword contract on package, category and module imports.
for _category in (
    _candles_module,
    _cycles_module,
    _momentum_module,
    _trend_module,
    _volatility_module,
    _volume_module,
    _utility_module,
    analytics,
    pine_studies,
):
    for _name in _category.__all__:
        _fn = getattr(_category, _name)
        if not _inspect.isfunction(_fn):
            continue
        _wrapped = _public_options(_fn)
        globals()[_name] = _wrapped
        setattr(_category, _name, _wrapped)
        setattr(_sys.modules[_fn.__module__], _name, _wrapped)

_ALIGNMENT_GUARDED_INDICATORS = []
for _indicator_name in dict.fromkeys(__all__):
    _candidate = globals().get(_indicator_name)
    if (
        _inspect.isroutine(_candidate)
        and _candidate is not test_indicator
        and _has_multiple_series_parameters(_candidate)
    ):
        _validated_candidate = _validate_series_alignment(_candidate)
        globals()[_indicator_name] = _validated_candidate
        _category_module_name = _candidate.__module__.rsplit(".", 1)[0]
        _category_module = _sys.modules.get(_category_module_name)
        if _category_module is not None and hasattr(_category_module, _indicator_name):
            setattr(_category_module, _indicator_name, _validated_candidate)
        _ALIGNMENT_GUARDED_INDICATORS.append(_indicator_name)
_ALIGNMENT_GUARDED_INDICATORS = tuple(sorted(_ALIGNMENT_GUARDED_INDICATORS))


_accessor_module._attach_help(globals())


def __info__():
    """
    Prints helpful environment information for debugging and support.
    """
    import os
    import platform

    print(f"📦 bamboo_ta version: {__version__}")
    print(f"🐍 Python version:    {platform.python_version()} [{_sys.executable}]")
    print(f"🖥 Platform:          {platform.system()} {platform.machine()} ({platform.platform()})")
    print(f"📁 Installed at:      {os.path.dirname(__file__)}")


def changes():
    """
    Print the changelog entries for the current version of the package.
    """
    from pathlib import Path

    package = Path(__file__).resolve().parent
    changelog = package / "CHANGELOG.md"
    if not changelog.is_file():
        changelog = package.parent / "CHANGELOG.md"
    try:
        lines = changelog.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        print("Unable to read changelog:", exc)
        return

    for start, line in enumerate(lines):
        if line.startswith(f"## [{__version__}]"):
            for entry in lines[start:]:
                if entry != line and entry.startswith("## ["):
                    break
                print(entry)
            return
    print(f"No changelog entry found for version {__version__}")
