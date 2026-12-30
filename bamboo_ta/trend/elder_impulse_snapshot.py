"""Closed-candle Elder Impulse Snapshot calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def elder_impulse_snapshot(
    close: pd.Series,
    length: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require aligned slopes of two MACD histograms and two closing EMAs on a single timeframe."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    fast = ema(close, 12) - ema(close, 26)
    slow = ema(close, 60) - ema(close, 130)
    first = fast - ema(fast, 9)
    second = slow - ema(slow, 45)
    quick = ema(close, length)
    long_line = ema(close, length * 5)
    bull = (
        (first > first.shift())
        & (second > second.shift())
        & (quick > quick.shift())
        & (long_line > long_line.shift())
    )
    bear = (
        (first < first.shift())
        & (second < second.shift())
        & (quick < quick.shift())
        & (long_line < long_line.shift())
    )
    result = pd.DataFrame(
        {"eis_bull": bull.astype(int), "eis_bear": bear.astype(int)}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


elder_impulse_snapshot.__doc__ = """
Name:
    Elder Impulse Snapshot

Description:
    Require aligned slopes of two MACD histograms and two closing EMAs on a single timeframe.

Sources:
    Elder Impulse Snapshot by stvch, Pine v4, revision 175747 (MPL-2.0).
    https://www.tradingview.com/script/7AoPDjAH/

Formula:
    fast = ema(close, 12) - ema(close, 26)
    slow = ema(close, 60) - ema(close, 130)
    first = fast - ema(fast, 9)
    second = slow - ema(slow, 45)
    quick = ema(close, length)
    long_line = ema(close, length * 5)
    bull = (first > first.shift()) & (second > second.shift()) & (quick > quick.shift()) &
    (long_line > long_line.shift())
    bear = (first < first.shift()) & (second < second.shift()) & (quick < quick.shift()) &
    (long_line < long_line.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: eis_bull=0, eis_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require aligned slopes of two MACD histograms and two closing EMAs on a single timeframe.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 13.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns eis_bull, eis_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    eis_bull:
        Event flag for bull (1 when true, otherwise 0).
    eis_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['eis_bull', 'eis_bear']] = bta.elder_impulse_snapshot(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.elder_impulse_snapshot(length=15, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("elder_impulse_snapshot", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(elder_impulse_snapshot)


if __name__ == "__main__":
    test()
