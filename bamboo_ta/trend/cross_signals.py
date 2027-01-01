"""Bamboo TA calculations for cross signals."""

# -*- coding: utf-8 -*-
# cross_signals.py

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def cross_signals(
    signal: pd.Series,
    level_a: float = 30.0,
    level_b: float = 70.0,
    above: bool = True,
    long: bool = True,
    as_bool: bool = False,
    trade_offset: int = 0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Cross Signals."""
    above = bool(above)
    long = bool(long)
    as_bool = bool(as_bool)
    trade_offset = int(trade_offset)
    offset = get_offset(offset)

    min_period = max(2, abs(trade_offset) + 2)
    working = verify_series(signal, min_period)

    if working is None:
        return None

    working = working.copy()

    def cross_value(series: pd.Series, value: float, direction: bool = True) -> pd.Series:
        if direction:
            cross = ((series.shift(1) <= value) & (series > value)).astype(int)
        else:
            cross = ((series.shift(1) >= value) & (series < value)).astype(int)
        return cross

    if above:
        entries = cross_value(working, level_a, direction=True)
        exits = -cross_value(working, level_b, direction=False)
    else:
        entries = cross_value(working, level_a, direction=False)
        exits = -cross_value(working, level_b, direction=True)

    trades = entries + exits
    trades_filled = trades.replace({0: np.nan}).ffill().fillna(0)
    trends = (trades_filled > 0).astype(int)

    if not long:
        trends = 1 - trends

    trade_changes = trends.diff().shift(trade_offset).fillna(0).astype(int)
    cross_entries = (trade_changes > 0).astype(int)
    cross_exits = (trade_changes < 0).abs().astype(int)

    cross_trend = trends
    cross_trades = trade_changes

    if as_bool:
        cross_trend = cross_trend.astype(bool)
        cross_trades = cross_trades.astype(int)
        cross_entries = cross_entries.astype(bool)
        cross_exits = cross_exits.astype(bool)
        cross_long = cross_trend
        cross_short = ~cross_trend
    else:
        cross_long = cross_trend
        cross_short = 1 - cross_trend

    columns = {
        "cross_trend": cross_trend,
        "cross_trades": cross_trades,
        "cross_entries": cross_entries,
        "cross_exits": cross_exits,
        "cross_long": cross_long,
        "cross_short": cross_short,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


cross_signals.__doc__ = """
Name:
    Cross Signals

Description:
    Cross Signals Indicator.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.cross_signals. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    above = bool(above)
    long = bool(long)
    as_bool = bool(as_bool)
    trade_offset = int(trade_offset)
    min_period = max(2, abs(trade_offset) + 2)
    entries = cross_value(working, level_a, direction=True)
    exits = -cross_value(working, level_b, direction=False)
    entries = cross_value(working, level_a, direction=False)

Availability:
    Leading missing rows on the default reference input: 0
    (cross_trend, cross_trades, cross_entries, cross_exits, cross_long, cross_short).

Interpretation:
    Read cross_trend alongside cross_trades on the same row. The individual fields are
    described below.

Parameters:
    - signal (pandas.Series): Input signal series indexed by candle.
    - level_a (float): Used in cross_value(working, level_a, direction=True). Default is 30.0.
    - level_b (float): Used in cross_value(working, level_b, direction=True). Default is 70.0.
    - above (bool): Enable the above option when true. Default is True.
    - long (bool): Enable the long option when true. Default is True.
    - as_bool (bool): Return Boolean flags. Default is False.
    - trade_offset (int): Used in abs(trade_offset). Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``cross_trend``, ``cross_trades``, ``cross_entries``, ``cross_exits``, ``cross_long``, ``cross_short``.

Column meaning + practical usage:
    cross_trend:
        cross trend (Cross Signals). Access this field with result['cross_trend'].
    cross_trades:
        cross trades (Cross Signals). Access this field with result['cross_trades'].
    cross_entries:
        cross entries (Cross Signals). Access this field with result['cross_entries'].
    cross_exits:
        cross exits (Cross Signals). Access this field with result['cross_exits'].
    cross_long:
        cross long (Cross Signals). Access this field with result['cross_long'].
    cross_short:
        cross short (Cross Signals). Access this field with result['cross_short'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['cross_trend', 'cross_trades', 'cross_entries', 'cross_exits', 'cross_long', 'cross_short']
    df[columns] = bta.cross_signals(df['close'].rolling(9).mean())

    # Method 2: Named result and individual column access
    result = bta.cross_signals(df['close'].rolling(9).mean())
    df['custom_cross_trend'] = result['cross_trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.cross_signals(df['close'].rolling(9).mean()).add_prefix('cross_signals_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'cross_trend']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.cross_signals(signal=df['close'].rolling(9).mean())

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cross_signals", alias="feature", signal=df['close'].rolling(9).mean())
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the cross_signals indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the cross_signals indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["cross_signals"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
