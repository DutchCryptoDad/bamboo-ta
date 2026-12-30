"""Buy hold entry filter on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def buy_hold_entry_filter(
    close: pd.Series,
    length: int = 200,
    fast: int = 12,
    slow: int = 26,
    distance: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Test for non-decreasing displacement from a long EMA while MACD remains nonpositive. Distance is in raw price units."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    bounded(distance, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = ema(close, length)
    gap = close - basis
    macd = ema(close, fast) - ema(close, slow)
    entry = (gap <= distance) & (gap >= lag(gap)) & (macd <= 0)
    table = pd.DataFrame(
        {
            "buy_hold_entry_filter_basis": basis,
            "buy_hold_entry_filter_gap": gap,
            "buy_hold_entry_filter_macd": macd,
            "buy_hold_entry_filter_entry": entry.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


buy_hold_entry_filter.__doc__ = """
Name:
    Buy Hold Entry Filter

Description:
    Test for non-decreasing displacement from a long EMA while MACD remains nonpositive.
    Distance is in raw price units.

Sources:
    Buy and Hold entry finder by Embit0one, Pine v4, revision 191293 (MPL-2.0).
    https://www.tradingview.com/script/KluLi3Zr/

Formula:
    basis = ema(close, length)
    gap = close - basis
    macd = ema(close, fast) - ema(close, slow)
    entry = (gap <= distance) & (gap >= lag(gap)) & (macd <= 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=0, gap=0, macd=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Test for non-decreasing displacement from a long EMA while MACD remains nonpositive.
    Distance is in raw price units.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 200.
    - fast (int): Fast in bars. Positive integer. Default is 12.
    - slow (int): Slow in bars. Positive integer. Default is 26.
    - distance (float): Nonnegative distance. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns buy_hold_entry_filter_basis, buy_hold_entry_filter_gap, buy_hold_entry_filter_macd, buy_hold_entry_filter_entry.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    buy_hold_entry_filter_basis:
        Current value of ema(close, length).
    buy_hold_entry_filter_gap:
        Current value of close - basis.
    buy_hold_entry_filter_macd:
        Current value of ema(close, fast) - ema(close, slow).
    buy_hold_entry_filter_entry:
        1 when true, otherwise 0. (gap <= distance) & (gap >= lag(gap)) & (macd <=
        0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['buy_hold_entry_filter_basis', 'buy_hold_entry_filter_gap', 'buy_hold_entry_filter_macd', 'buy_hold_entry_filter_entry']] = bta.buy_hold_entry_filter(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.buy_hold_entry_filter(length=201, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("buy_hold_entry_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(buy_hold_entry_filter)


if __name__ == "__main__":
    test()
