"""Trend Signals indicator (Series-first API)."""

import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def trend_signals(
    trend: pd.Series | pd.DataFrame,
    trend_column: str | None = None,
    *,
    as_bool: bool = False,
    trade_offset: int = 0,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Trend Signals."""
    drift = max(int(drift), 1)
    trade_offset = int(trade_offset)
    offset = get_offset(offset)

    if isinstance(trend, pd.DataFrame):
        if not trend_column:
            raise ValueError("trend_column is required when passing a DataFrame")
        if trend_column not in trend.columns:
            raise KeyError(f"DataFrame must contain '{trend_column}' column")
        trend_series = trend[trend_column]
    else:
        trend_series = trend

    trend_series = verify_series(trend_series, drift + 1)
    if trend_series is None:
        return None

    trend_int = trend_series.astype(int)
    trades = trend_int.diff(drift).shift(trade_offset).fillna(0).astype(int)
    entries = (trades > 0).astype(int)
    exits = (trades < 0).abs().astype(int)

    if as_bool:
        trend_output = trend_int.astype(bool)
        entries = entries.astype(bool)
        exits = exits.astype(bool)
    else:
        trend_output = trend_int

    result = pd.DataFrame(
        {
            "trend": trend_output,
            "trades": trades,
            "entries": entries,
            "exits": exits,
        },
        index=trend_series.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


trend_signals.__doc__ = """
Name:
    Trend Signals

Description:
    Converts a binary trend series (0/1 or False/True) into trades, entries, and exits
        suitable for backtests. The primary API accepts a Series; DataFrame + column is
        supported solely for backward compatibility.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.trend_signals. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    drift = max(int(drift), 1)
    trade_offset = int(trade_offset)

Availability:
    Leading missing rows on the default reference input: 0
    (trend, trades, entries, exits).

Interpretation:
    Read trend alongside trades on the same row. The individual fields are described below.

Parameters:
    - trend (pandas.Series | pandas.DataFrame): Used in trend_column not in trend.columns.
    - trend_column (str | None): Used in trend_column not in trend.columns. Default is None.
    - as_bool (bool): Return Boolean flags. Default is False.
    - trade_offset (int): Used in trend_int.diff(drift).shift(trade_offset). Default is 0.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``trend``, ``trades``, ``entries``, ``exits``.

Column meaning + practical usage:
    trend:
        Trend component. Distinguish the current state from a change of state.
    trades:
        Calculation in local variables:
        trend_int.diff(drift).shift(trade_offset).fillna(0).astype(int)
    entries:
        entries (Trend Signals). Access this field with result['entries'].
    exits:
        exits (Trend Signals). Access this field with result['exits'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend', 'trades', 'entries', 'exits']
    df[columns] = bta.trend_signals((df['close'] > df['close'].shift()).astype(int))

    # Method 2: Named result and individual column access
    result = bta.trend_signals((df['close'] > df['close'].shift()).astype(int))
    df['custom_trend'] = result['trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.trend_signals((df['close'] > df['close'].shift()).astype(int)).add_prefix('trend_signals_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.trend_signals(trend=(df['close'] > df['close'].shift()).astype(int))

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_signals", alias="feature", trend=(df['close'] > df['close'].shift()).astype(int))
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the trend_signals indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the trend_signals indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["trend_signals"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
