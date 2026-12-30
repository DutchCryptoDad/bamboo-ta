"""Bamboo TA calculations for schaff trend cycle."""

# -*- coding: utf-8 -*-
# schaff_trend_cycle.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def schaff_trend_cycle(
    close: pd.Series,
    tc_length: int = 10,
    fast: int = 12,
    slow: int = 26,
    factor: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Schaff Trend Cycle (STC)."""
    min_period = slow + tc_length
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    if slow < fast:
        fast, slow = slow, fast

    fast_ma = close.ewm(span=fast, adjust=False).mean()
    slow_ma = close.ewm(span=slow, adjust=False).mean()
    xmacd = fast_ma - slow_ma

    stc, pf = _schaff_tc_calculation(close.index, xmacd, tc_length, factor)

    columns = {
        f"STC_{fast}_{slow}_{tc_length}": stc,
        f"STC_MACD_{fast}_{slow}_{tc_length}": xmacd,
        f"STC_STOCH_{fast}_{slow}_{tc_length}": pf,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


def _schaff_tc_calculation(
    index, xmacd: pd.Series, tc_length: int, factor: float
) -> tuple[pd.Series, pd.Series]:
    """
    Internal Schaff Trend Cycle computation on MACD values.
    """
    lowest_xmacd = xmacd.rolling(window=tc_length).min()
    highest_xmacd = xmacd.rolling(window=tc_length).max()

    xmacd_range = highest_xmacd - lowest_xmacd
    xmacd_range = xmacd_range.where(xmacd_range != 0, 1)

    m = len(xmacd)
    stoch1 = np.zeros(m)
    pf = np.zeros(m)

    lowest_xmacd_values = lowest_xmacd.to_numpy()
    xmacd_range_values = xmacd_range.to_numpy()
    xmacd_values = xmacd.to_numpy()
    for i in range(1, m):
        lx = lowest_xmacd_values[i]
        xr = xmacd_range_values[i]
        if pd.notna(lx) and pd.notna(xr):
            stoch1[i] = 100 * ((xmacd_values[i] - lx) / xr)
        else:
            stoch1[i] = stoch1[i - 1]

        pf[i] = pf[i - 1] + (factor * (stoch1[i] - pf[i - 1]))

    pf_series = pd.Series(pf, index=index)

    lowest_pf = pf_series.rolling(window=tc_length).min()
    highest_pf = pf_series.rolling(window=tc_length).max()

    pf_range = highest_pf - lowest_pf
    pf_range = pf_range.where(pf_range != 0, 1)

    stoch2 = np.zeros(m)
    pff = np.zeros(m)

    lowest_pf_values = lowest_pf.to_numpy()
    pf_range_values = pf_range.to_numpy()
    pf_series_values = pf_series.to_numpy()
    for i in range(1, m):
        lp = lowest_pf_values[i]
        pr = pf_range_values[i]
        if pd.notna(lp) and pd.notna(pr):
            stoch2[i] = 100 * ((pf_series_values[i] - lp) / pr)
        else:
            stoch2[i] = stoch2[i - 1]

        pff[i] = pff[i - 1] + (factor * (stoch2[i] - pff[i - 1]))

    return pd.Series(pff, index=index), pf_series


schaff_trend_cycle.__doc__ = """
Name:
    Schaff Trend Cycle (STC)

Description:
    The Schaff Trend Cycle applies two cascaded stochastic calculations to the MACD
            line to create a faster, cycle-aware oscillator. The result blends trend-following
            (MACD) and timing (stochastic) concepts to reduce lag while preserving early signals.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.schaff_trend_cycle. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = slow + tc_length
    fast_ma = close.ewm(span=fast, adjust=False).mean()
    slow_ma = close.ewm(span=slow, adjust=False).mean()
    xmacd = fast_ma - slow_ma
    stc, pf = _schaff_tc_calculation(close.index, xmacd, tc_length, factor)

Availability:
    Leading missing rows on the default reference input: 0
    (STC_12_26_10, STC_MACD_12_26_10, STC_STOCH_12_26_10).

Interpretation:
    Read STC_12_26_10 alongside STC_MACD_12_26_10 on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - tc_length (int): TC window in bars. Default is 10.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - factor (float): Used in _schaff_tc_calculation(close.index, xmacd, tc_length, factor). Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STC_12_26_10``, ``STC_MACD_12_26_10``, ``STC_STOCH_12_26_10``.

Column meaning + practical usage:
    STC_12_26_10:
        STC (Schaff Trend Cycle (STC)). Access this field with result['STC_12_26_10'].
    STC_MACD_12_26_10:
        Fast moving average minus slow moving average.
    STC_STOCH_12_26_10:
        STC STOCH (Schaff Trend Cycle (STC)). Access this field with
        result['STC_STOCH_12_26_10'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STC_12_26_10', 'STC_MACD_12_26_10', 'STC_STOCH_12_26_10']
    df[columns] = bta.schaff_trend_cycle(df['close'])

    # Method 2: Named result and individual column access
    result = bta.schaff_trend_cycle(df['close'])
    df['custom_STC_12_26_10'] = result['STC_12_26_10']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.schaff_trend_cycle(df['close']).add_prefix('schaff_trend_cycle_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.schaff_trend_cycle()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STC_12_26_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("schaff_trend_cycle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the schaff_trend_cycle indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the schaff_trend_cycle indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["schaff_trend_cycle"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
