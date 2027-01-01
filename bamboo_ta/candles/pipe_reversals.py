"""Closed-candle Pipe Reversals calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._chart_windows import first, raw_span
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pipe_reversals(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require next-bar close confirmation after the first qualifying pair of overlapping wide candles near similar lows or highs. The bottom midpoint window stays at ten."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    mid = (high + low) / 2
    span = raw_span(high, low, close)
    wide = np.maximum(span, span.shift()) > mean(span, length)
    bottom = (
        wide
        & (close > open_)
        & (abs(ratio(low - low.shift(), low)) <= 0.05)
        & (high > 0.4 * (high - low).shift() + low)
        & (high.shift() > 0.2 * (high - low) + low)
        & (mid < mean(mid, 10))
        & (mid.shift() < mean(mid, 10).shift())
    )
    top = (
        wide
        & (close < open_)
        & (abs(ratio(high - high.shift(), high)) <= 0.05)
        & (low < high - 0.4 * (high - low).shift())
        & (low.shift() < high - 0.2 * (high - low))
        & (mid > mean(mid, length))
        & (mid.shift() > mean(mid, length).shift())
    )
    bull = first(bottom).shift(fill_value=False) & (close > high.shift()) & (close > open_)
    bear = first(top).shift(fill_value=False) & (close < low.shift()) & (close < open_)
    result = pd.DataFrame(
        {"pipev_bull": bull.astype(int), "pipev_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pipe_reversals.__doc__ = """
Name:
    Pipe Reversals

Description:
    Require next-bar close confirmation after the first qualifying pair of overlapping wide candles near similar lows or highs.
    The bottom midpoint window stays at ten.

Sources:
    Pipe tops & bottoms v1.0 by kypexin, Pine v5, revision 229126 (MPL-2.0).
    https://www.tradingview.com/script/rXSI1QFI/

Formula:
    mid = (high + low) / 2
    span = raw_span(high, low, close)
    wide = np.maximum(span, span.shift()) > mean(span, length)
    bottom = wide & (close > open_) & (abs(ratio(low - low.shift(), low)) <= 0.05) & (high >
    0.4 * (high - low).shift() + low) & (high.shift() > 0.2 * (high - low) + low) & (mid <
    mean(mid, 10)) & (mid.shift() < mean(mid, 10).shift())
    top = wide & (close < open_) & (abs(ratio(high - high.shift(), high)) <= 0.05) & (low <
    high - 0.4 * (high - low).shift()) & (low.shift() < high - 0.2 * (high - low)) & (mid >
    mean(mid, length)) & (mid.shift() > mean(mid, length).shift())
    bull = first(bottom).shift(fill_value=False) & (close > high.shift()) & (close > open_)
    bear = first(top).shift(fill_value=False) & (close < low.shift()) & (close < open_)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pipev_bull=0, pipev_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require next-bar close confirmation after the first qualifying pair of overlapping wide candles near similar lows or highs.
    Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pipev_bull, pipev_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pipev_bull:
        Event flag for bull (1 when true, otherwise 0).
    pipev_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pipev_bull', 'pipev_bear']] = bta.pipe_reversals(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.pipe_reversals(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pipe_reversals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pipe_reversals)


if __name__ == "__main__":
    test()
