"""Bamboo TA calculations for breakouts."""

# -*- coding: utf-8 -*-
# breakouts.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def breakouts(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """S/R Breakouts and Retests."""
    length = max(int(length), 1)
    min_period = length * 2 + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close)):
        return None

    high = high.copy()
    low = low.copy()
    close = close.copy()

    pl = low.rolling(window=length * 2 + 1).min()
    ph = high.rolling(window=length * 2 + 1).max()

    s_yLoc = low.shift(length + 1).where(
        low.shift(length + 1) > low.shift(length - 1), low.shift(length - 1)
    )
    r_yLoc = high.shift(length + 1).where(
        high.shift(length + 1) > high.shift(length - 1), high.shift(length + 1)
    )

    cu = close < s_yLoc.shift(length)
    co = close > r_yLoc.shift(length)

    s1 = (high >= s_yLoc.shift(length)) & (close <= pl.shift(length))
    s2 = (
        (high >= s_yLoc.shift(length))
        & (close >= pl.shift(length))
        & (close <= s_yLoc.shift(length))
    )
    s3 = (high >= pl.shift(length)) & (high <= s_yLoc.shift(length))
    s4 = (high >= pl.shift(length)) & (high <= s_yLoc.shift(length)) & (close < pl.shift(length))

    r1 = (low <= r_yLoc.shift(length)) & (close >= ph.shift(length))
    r2 = (
        (low <= r_yLoc.shift(length))
        & (close <= ph.shift(length))
        & (close >= r_yLoc.shift(length))
    )
    r3 = (low <= ph.shift(length)) & (low >= r_yLoc.shift(length))
    r4 = (low <= ph.shift(length)) & (low >= r_yLoc.shift(length)) & (close > ph.shift(length))

    support_level = pl.diff().where(pl.diff().notna())
    resistance_level = ph.diff().where(ph.diff().notna())

    support_level = support_level.combine_first(support_level.shift())
    resistance_level = resistance_level.combine_first(resistance_level.shift())

    columns = {
        "support_level": support_level,
        "resistance_level": resistance_level,
        "support_breakout": cu,
        "resistance_breakout": co,
        "support_retest": (s1 | s2 | s3 | s4).astype(int),
        "potential_support_retest": (s1 | s2 | s3).astype(int),
        "resistance_retest": (r1 | r2 | r3 | r4).astype(int),
        "potential_resistance_retest": (r1 | r2 | r3).astype(int),
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


breakouts.__doc__ = """
Name:
    S/R Breakouts and Retests

Description:
    Makes it easy to work with Support and Resistance.
        Find Retests, Breakouts, and the next levels.

        https://www.tradingview.com/script/iHKi8BGJ-S-R-Breakouts-and-Retests/

Sources:
    Bamboo TA implementation in bamboo_ta.trend.breakouts. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length * 2 + 1
    pl = low.rolling(window=length * 2 + 1).min()
    ph = high.rolling(window=length * 2 + 1).max()
    s_yLoc = low.shift(length + 1).where(low.shift(length + 1) > low.shift(length - 1), low.shift(length - 1))
    r_yLoc = high.shift(length + 1).where(high.shift(length + 1) > high.shift(length - 1), high.shift(length + 1))
    cu = close < s_yLoc.shift(length)
    co = close > r_yLoc.shift(length)
    s1 = (high >= s_yLoc.shift(length)) & (close <= pl.shift(length))

Availability:
    Leading missing rows on the default reference input: 41
    (support_level, resistance_level); 0 (support_breakout, resistance_breakout,
    support_retest, potential_support_retest, resistance_retest, potential_resistance_retest).

Interpretation:
    Read support_level alongside resistance_level on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``support_level``, ``resistance_level``, ``support_breakout``, ``resistance_breakout``, ``support_retest``, ``potential_support_retest``, ``resistance_retest``, ``potential_resistance_retest``.

Column meaning + practical usage:
    support_level:
        support level (S/R Breakouts and Retests). Access this field with
        result['support_level'].
    resistance_level:
        resistance level (S/R Breakouts and Retests). Access this field with
        result['resistance_level'].
    support_breakout:
        Calculation in local variables: close < s_yLoc.shift(length)
    resistance_breakout:
        Calculation in local variables: close > r_yLoc.shift(length)
    support_retest:
        Calculation in local variables: (s1 | s2 | s3 | s4).astype(int)
    potential_support_retest:
        Calculation in local variables: (s1 | s2 | s3).astype(int)
    resistance_retest:
        Calculation in local variables: (r1 | r2 | r3 | r4).astype(int)
    potential_resistance_retest:
        Calculation in local variables: (r1 | r2 | r3).astype(int)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['support_level', 'resistance_level', 'support_breakout', 'resistance_breakout', 'support_retest', 'potential_support_retest', 'resistance_retest', 'potential_resistance_retest']
    df[columns] = bta.breakouts(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.breakouts(df['high'], df['low'], df['close'])
    df['custom_support_level'] = result['support_level']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.breakouts(df['high'], df['low'], df['close']).add_prefix('breakouts_')
    df = df.join(result)

    # Practical usage: select rows where support_breakout is active
    signals = df.loc[df['support_breakout'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.breakouts()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breakouts", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/iHKi8BGJ-S-R-Breakouts-and-Retests/
"""


def test():
    """
    Test function for the breakouts indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the breakouts indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["breakouts"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
