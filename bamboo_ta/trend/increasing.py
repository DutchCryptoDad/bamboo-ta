"""Bamboo TA calculations for increasing."""

# -*- coding: utf-8 -*-
# increasing.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def increasing(
    close: pd.Series,
    length: int = 1,
    strict: bool = False,
    as_int: bool = True,
    percent: float | None = None,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Increasing Indicator."""
    length = max(int(length), 1)
    drift = max(int(drift), 1)
    close = verify_series(close, length + drift)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    if percent is not None and percent > 0:
        close_adjusted = (1 + 0.01 * percent) * close
        percent_suffix = f"_{percent}pct"
    else:
        close_adjusted = close
        percent_suffix = ""

    if strict:
        increasing_series = close > close_adjusted.shift(drift)
        for i in range(2, length + 1):
            increasing_series = increasing_series & (
                close.shift(i - 1 - drift) > close_adjusted.shift(i - drift)
            )
        increasing_series = increasing_series.fillna(False)
        name = f"strict_increasing{percent_suffix}"
    else:
        increasing_series = close.diff(length) > 0
        name = f"increasing{percent_suffix}"

    if as_int:
        increasing_series = increasing_series.astype(int)

    if prefix:
        name = f"{prefix}_{name}"

    increasing_series.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0 if as_int else None)
    increasing_series = apply_offset_and_fill(
        increasing_series,
        offset=offset,
        fillna=fill_value,
    )
    return increasing_series


increasing.__doc__ = """
Name:
    Increasing Indicator

Description:
    Flags when a Series has increased over a specified lookback. Supports a strict mode that
        requires every step to increase and an optional percentage tolerance.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.increasing. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    drift = max(int(drift), 1)
    close_adjusted = (1 + 0.01 * percent) * close
    increasing_series = close > close_adjusted.shift(drift)
    increasing_series = increasing_series & (close.shift(i - 1 - drift) > close_adjusted.shift(i - drift))
    increasing_series = increasing_series.fillna(False)
    increasing_series = close.diff(length) > 0
    fill_value = resolve_fillna(fillna, numeric_default=0 if as_int else None)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in increasing between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - strict (bool): Enable the strict option when true. Default is False.
    - as_int (bool): Return integer flags for conditions. Default is True.
    - percent (float | None): Used in percent > 0. Default is None.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``increasing``.

Column meaning + practical usage:
    increasing:
        Track changes in increasing between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['increasing'] = bta.increasing(df['close'])

    # Method 2: Named result and custom column
    result = bta.increasing(df['close'])
    df['custom_increasing'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.increasing(df['close']).rename('increasing_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.increasing()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'increasing']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("increasing", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the increasing indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["increasing"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
