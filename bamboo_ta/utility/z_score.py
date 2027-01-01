"""Bamboo TA calculations for z score."""

# -*- coding: utf-8 -*-
# z_score.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def z_score(
    series: pd.Series,
    window: int = 500,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Z-Score."""
    if window <= 0:
        raise ValueError("window must be positive")

    series = verify_series(series, window)
    offset = get_offset(offset)

    if series is None:
        return None

    mean = series.rolling(window=window, min_periods=1).mean()
    std = series.rolling(window=window, min_periods=1).std(ddof=0)
    zscore = (series - mean) / std
    zscore = zscore.fillna(0.0)

    name = series.name or "z_score"
    if prefix:
        name = f"{prefix}_{name}"
    zscore.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    zscore = apply_offset_and_fill(zscore, offset=offset, fillna=fill_value)
    return zscore


z_score.__doc__ = """
Name:
    Z-Score

Description:
    Measures how many standard deviations a value is from the rolling mean.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.z_score. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    mean = series.rolling(window=window, min_periods=1).mean()
    std = series.rolling(window=window, min_periods=1).std(ddof=0)
    zscore = (series - mean) / std
    zscore = zscore.fillna(0.0)
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in close between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - series (pandas.Series): Input values.
    - window (int): Number of observations in the window. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``close``.

Column meaning + practical usage:
    close:
        Closing value for the output candle.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['close'] = bta.z_score(df['close'])

    # Method 2: Named result and custom column
    result = bta.z_score(df['close'])
    df['custom_z_score'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.z_score(df['close']).rename('z_score_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'close']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.z_score(series=df['close'])

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("z_score", alias="feature", series=df['close'])
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the z_score indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["z_score"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
