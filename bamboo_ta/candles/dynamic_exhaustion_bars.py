"""Bamboo TA calculations for dynamic exhaustion bars."""

# -*- coding: utf-8 -*-
# dynamic_exhaustion_bars.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def dynamic_exhaustion_bars(
    close: pd.Series,
    window: int = 500,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Dynamic Leledc Exhaustion Bars."""
    # Validate input
    min_length = max(window, 5)
    close = verify_series(close, min_length)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate percentage change
    pct_change = close.pct_change()

    # Calculate z-score of percentage change
    mean = pct_change.rolling(window=window).mean()
    std = pct_change.rolling(window=window).std()
    zscore = (pct_change - mean) / std

    # Smooth z-score with SMA
    zscore_smooth = zscore.rolling(window=3).mean()
    zscore_smooth = zscore_smooth.fillna(1.0)

    # Identify exhaustion candles
    maj_qual = (zscore_smooth > 1.5).astype(float)
    min_qual = (zscore_smooth < -1.5).astype(float)

    # Calculate exhaustion lengths (rolling sum over 5 periods)
    maj_len = maj_qual.rolling(window=5).sum()
    min_len = min_qual.rolling(window=5).sum()

    # Calculate final exhaustion bars
    leledc_major = ((maj_qual == 1) & (maj_len > 2)).astype(float)
    leledc_minor = ((min_qual == 1) & (min_len > 2)).astype(float)

    columns = {"leledc_major": leledc_major, "leledc_minor": leledc_minor}

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


dynamic_exhaustion_bars.__doc__ = """
Name:
    Dynamic Leledc Exhaustion Bars

Description:
    An adaptive version of the Leledc Exhaustion Bars indicator that adjusts
        its thresholds dynamically based on the recent statistical distribution of
        price changes.  Instead of fixed thresholds it computes Z-scores of
        percentage price changes over a rolling window and uses the 90th / 10th
        percentile of those Z-scores to define major and minor exhaustion levels.
        This makes the indicator self-calibrating across different market regimes
        and volatility environments.

        Key Features:
        - Dynamically computed exhaustion thresholds (no fixed parameter tuning)
        - Uses Z-score of percentage change to normalise across assets/timeframes
        - Identifies both major (strong) and minor (weaker) exhaustion signals
        - Positive values = upward exhaustion (potential bearish reversal)
        - Negative values = downward exhaustion (potential bullish reversal)

Sources:
    Bamboo TA implementation in bamboo_ta.candles.dynamic_exhaustion_bars. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_length = max(window, 5)
    pct_change = close.pct_change()
    mean = pct_change.rolling(window=window).mean()
    std = pct_change.rolling(window=window).std()
    zscore = (pct_change - mean) / std
    zscore_smooth = zscore.rolling(window=3).mean()
    zscore_smooth = zscore_smooth.fillna(1.0)
    maj_len = maj_qual.rolling(window=5).sum()

Availability:
    Leading missing rows on the default reference input: 0
    (leledc_major, leledc_minor).

Interpretation:
    Read leledc_major alongside leledc_minor on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - window (int): Number of observations in the window. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``leledc_major``, ``leledc_minor``.

Column meaning + practical usage:
    leledc_major:
        Calculation in local variables: ((maj_qual == 1) & (maj_len > 2)).astype(float)
    leledc_minor:
        Calculation in local variables: ((min_qual == 1) & (min_len > 2)).astype(float)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['leledc_major', 'leledc_minor']
    df[columns] = bta.dynamic_exhaustion_bars(df['close'])

    # Method 2: Named result and individual column access
    result = bta.dynamic_exhaustion_bars(df['close'])
    df['custom_leledc_major'] = result['leledc_major']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.dynamic_exhaustion_bars(df['close']).add_prefix('dynamic_exhaustion_bars_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.dynamic_exhaustion_bars()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'leledc_major']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dynamic_exhaustion_bars", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Dynamic exhaustion analysis based on Leledc methodology
"""


def test():
    """
    Test function for the dynamic_exhaustion_bars indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the dynamic_exhaustion_bars indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from the package root
        from bamboo_ta import test_indicator

        # Test the dynamic_exhaustion_bars indicator
        test_indicator(globals()["dynamic_exhaustion_bars"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
