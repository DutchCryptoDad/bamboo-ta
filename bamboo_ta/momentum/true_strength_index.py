"""Bamboo TA calculations for true strength index."""

# -*- coding: utf-8 -*-
# true_strength_index.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def true_strength_index(
    close: pd.Series,
    window_slow: int = 25,
    window_fast: int = 13,
    scalar: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """True Strength Index (TSI)."""
    min_period = max(window_slow, window_fast) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    fill_as_bool = isinstance(fillna, bool) and fillna
    min_periods_r = 0 if fill_as_bool else window_slow
    min_periods_s = 0 if fill_as_bool else window_fast

    diff_close = close.diff()

    smoothed = (
        diff_close.ewm(span=window_slow, min_periods=min_periods_r, adjust=False)
        .mean()
        .ewm(span=window_fast, min_periods=min_periods_s, adjust=False)
        .mean()
    )
    smoothed_abs = (
        diff_close.abs()
        .ewm(span=window_slow, min_periods=min_periods_r, adjust=False)
        .mean()
        .ewm(span=window_fast, min_periods=min_periods_s, adjust=False)
        .mean()
    )

    tsi = scalar * (smoothed / smoothed_abs)

    name = f"TSI_{window_slow}_{window_fast}"
    if prefix:
        name = f"{prefix}_{name}"
    tsi.name = name

    fill_value = resolve_fillna(fillna)
    tsi = apply_offset_and_fill(tsi, offset=offset, fillna=fill_value)
    return tsi


true_strength_index.__doc__ = """
Name:
    True Strength Index (TSI)

Description:
    Double-smoothed momentum oscillator developed by William Blau. Highlights both
        trend direction and exhaustion extremes.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.true_strength_index. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(window_slow, window_fast) + 1
    fill_as_bool = isinstance(fillna, bool) and fillna
    diff_close = close.diff()
    smoothed = diff_close.ewm(span=window_slow, min_periods=min_periods_r, adjust=False).mean().ewm(span=window_fast, min_periods=min_periods_s, adjust=False).mean()
    tsi = scalar * (smoothed / smoothed_abs)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 37 leading missing rows.

Interpretation:
    Track changes in TSI_25_13 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - window_slow (int): Used in max(window_slow, window_fast). Default is 25.
    - window_fast (int): Used in max(window_slow, window_fast). Default is 13.
    - scalar (float): Scale factor applied to the calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``TSI_25_13``.

Column meaning + practical usage:
    TSI_25_13:
        Track changes in TSI_25_13 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['TSI_25_13'] = bta.true_strength_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.true_strength_index(df['close'])
    df['custom_true_strength_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.true_strength_index(df['close']).rename('true_strength_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.true_strength_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'TSI_25_13']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("true_strength_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the true_strength_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the true_strength_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["true_strength_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
