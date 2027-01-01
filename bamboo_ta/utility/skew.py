"""Bamboo TA calculations for skew."""

# -*- coding: utf-8 -*-
# skew.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def _causal(close, length, min_periods):
    """Isolate each window from pandas' whole-array numerical centering."""
    if length <= 0:
        raise ValueError("length must be greater than 0")
    close = verify_series(close, length)
    if close is None:
        return None
    minimum = int(min_periods) if min_periods and min_periods > 0 else length
    result = close.rolling(length, min_periods=minimum).apply(pd.Series.skew, raw=False)
    return result.rename(f"skew_{length}")


def skew(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Rolling Skewness."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    result = close.rolling(window=length, min_periods=min_periods).skew()

    name = f"skew_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


skew.__doc__ = """
Name:
    Rolling Skewness

Description:
    Measures asymmetry of returns using a rolling skew computation.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.skew. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Use lookahead=False to avoid future observations in historical estimates. Default
    reference input, before filling or shifting: 29 leading missing rows.

Interpretation:
    Track changes in skew_30 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Minimum observations required for a valid window. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``skew_30``.

Column meaning + practical usage:
    skew_30:
        Track changes in skew_30 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['skew_30'] = bta.skew(df['close'])

    # Method 2: Named result and custom column
    result = bta.skew(df['close'])
    df['custom_skew'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.skew(df['close']).rename('skew_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.skew()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'skew_30']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("skew", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the skew indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["skew"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
