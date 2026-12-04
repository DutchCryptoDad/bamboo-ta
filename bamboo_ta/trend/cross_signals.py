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

Parameters:
    - signal (pandas.Series): Controls the signal calculation.
    - level_a (float): Controls the level a calculation. Default is 30.0.
    - level_b (float): Controls the level b calculation. Default is 70.0.
    - above (bool): Controls the above calculation. Default is True.
    - long (bool): Controls the long calculation. Default is True.
    - as_bool (bool): Controls the as bool calculation. Default is False.
    - trade_offset (int): Controls the trade offset calculation. Default is 0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``cross_trend``, ``cross_trades``, ``cross_entries``, ``cross_exits``, ``cross_long``, ``cross_short``.

Column meaning + practical usage:
    cross_trend:
        Output component; interpret its level or state using the Description and Formula above.
    cross_trades:
        Output component; interpret its level or state using the Description and Formula above.
    cross_entries:
        Output component; interpret its level or state using the Description and Formula above.
    cross_exits:
        Output component; interpret its level or state using the Description and Formula above.
    cross_long:
        Output component; interpret its level or state using the Description and Formula above.
    cross_short:
        Output component; interpret its level or state using the Description and Formula above.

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
        test_indicator(globals()['cross_signals'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
