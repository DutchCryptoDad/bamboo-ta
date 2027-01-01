"""Profit trailing stop on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, highest, lowest
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def profit_trailing_stop(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    atr_length: int = 39,
    multiplier: float = 2.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Offset the highest low and lowest high by ATR. Compare price with profit levels anchored at the previous typical price."""
    positive(length=length)
    positive(atr_length=atr_length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    unit = chart_atr(high, low, close, atr_length)
    pivot = lag((high + low + close) / 3)
    long_stop = highest(low, length) - unit
    short_stop = lowest(high, length) + unit
    target = pivot + multiplier * unit
    trail = pivot - multiplier * unit
    entry = cross_up(close - long_stop)
    exit_long = cross_up(short_stop - close)
    profit = cross_up(close - target)
    loss = cross_up(trail - close)
    table = pd.DataFrame(
        {
            "profit_trailing_stop_long_stop": long_stop,
            "profit_trailing_stop_short_stop": short_stop,
            "profit_trailing_stop_target": target,
            "profit_trailing_stop_trail": trail,
            "profit_trailing_stop_entry": entry.astype(int),
            "profit_trailing_stop_exit_long": exit_long.astype(int),
            "profit_trailing_stop_profit": profit.astype(int),
            "profit_trailing_stop_loss": loss.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


profit_trailing_stop.__doc__ = """
Name:
    Profit Trailing Stop

Description:
    Offset the highest low and lowest high by ATR. Compare price with profit levels
    anchored at the previous typical price.

Sources:
    Profit Trailing Stop Loss by ceyhun, Pine v4, revision 216667 (MPL-2.0).
    https://www.tradingview.com/script/gfdWdDrn/

Formula:
    unit = chart_atr(high, low, close, atr_length)
    pivot = lag((high + low + close) / 3)
    long_stop = highest(low, length) - unit
    short_stop = lowest(high, length) + unit
    target = pivot + multiplier * unit
    trail = pivot - multiplier * unit
    entry = cross_up(close - long_stop)
    exit_long = cross_up(short_stop - close)
    profit = cross_up(close - target)
    loss = cross_up(trail - close)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    long_stop=38, short_stop=38, target=38, trail=38.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Offset the highest low and lowest high by ATR. Compare price with profit levels
    anchored at the previous typical price.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - atr_length (int): Atr length in bars. Positive integer. Default is 39.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns profit_trailing_stop_long_stop, profit_trailing_stop_short_stop, profit_trailing_stop_target, profit_trailing_stop_trail, profit_trailing_stop_entry, profit_trailing_stop_exit_long, profit_trailing_stop_profit, profit_trailing_stop_loss.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    profit_trailing_stop_long_stop:
        Current value of highest(low, length) - unit.
    profit_trailing_stop_short_stop:
        Current value of lowest(high, length) + unit.
    profit_trailing_stop_target:
        Current value of pivot + multiplier * unit.
    profit_trailing_stop_trail:
        Current value of pivot - multiplier * unit.
    profit_trailing_stop_entry:
        1 when true, otherwise 0. cross_up(close - long_stop).
    profit_trailing_stop_exit_long:
        1 when true, otherwise 0. cross_up(short_stop - close).
    profit_trailing_stop_profit:
        1 when true, otherwise 0. cross_up(close - target).
    profit_trailing_stop_loss:
        1 when true, otherwise 0. cross_up(trail - close).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['profit_trailing_stop_long_stop', 'profit_trailing_stop_short_stop', 'profit_trailing_stop_target', 'profit_trailing_stop_trail', 'profit_trailing_stop_entry', 'profit_trailing_stop_exit_long', 'profit_trailing_stop_profit', 'profit_trailing_stop_loss']] = bta.profit_trailing_stop(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.profit_trailing_stop(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("profit_trailing_stop", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(profit_trailing_stop)


if __name__ == "__main__":
    test()
