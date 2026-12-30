"""Closed-candle Tweezers And Kangaroo Tail calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._trailing import hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def tweezers_and_kangaroo_tail(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 5,
    limit: int = 12,
    span: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify paired wicks and isolated reversal tails with room to the preceding swing."""
    positive(length=length)
    positive(limit=limit)
    positive(span=span)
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
    upper = high - np.maximum(close, open_)
    lower = np.minimum(close, open_) - low

    def pair(price, wick):
        edge = price == highest(price, length)
        valid = wick > 0
        hit = pd.Series(False, index=price.index)
        for k in range(1, min(limit + 1, len(price))):
            other = wick.shift(k)
            size = np.maximum(wick, other)
            valid = valid & (other > 0)
            hit |= (
                valid
                & edge.shift(k, fill_value=False)
                & (size <= 1.5 * np.minimum(wick, other))
                & ((price - price.shift(k)).abs() < size * 0.2)
            )
            valid = valid & (price > price.shift(k))
        return hit

    body = (close - open_).abs()
    inside = (
        (np.minimum(open_, close) > low.shift())
        & (np.maximum(open_, close) < high.shift())
        & (body > 0)
    )
    average = mean(upper, 50)
    amplitude = 5 * chart_atr(high, low, close, 50)
    top = high == highest(high, span)
    bottom = low == lowest(low, span)
    direction = hold(top & ~bottom, bottom & ~top)
    swings = direction.ne(direction.shift()).cumsum()
    point = high.where(direction > 0, -low)
    best = point.groupby(swings).cummax()
    pos = pd.Series(np.arange(len(close)), index=close.index)
    at = pos.where(best > best.shift()).where(direction == direction.shift(), pos).ffill()
    anchor = best.shift().where(swings != swings.shift()).ffill()
    prior = at.shift().where(swings != swings.shift()).ffill()
    room = inside & (point == best) & (best + anchor > amplitude) & (at - prior > 8)

    def tail(wick):
        return room & (wick >= 3 * body) & (wick >= 2 * average)

    bear = (
        tail(upper) & top & (direction > 0) & (np.maximum(open_, close) <= low + (high - low) / 3)
    )
    bull = (
        tail(lower)
        & bottom
        & (direction < 0)
        & (np.minimum(open_, close) >= high - (high - low) / 3)
    )
    values = pair(high, upper), pair(-low, lower), bear, bull
    result = pd.DataFrame(
        dict(zip(["tkt_top", "tkt_bottom", "tkt_bear", "tkt_bull"], values, strict=True)),
        index=open_.index,
    )
    for label in ["tkt_top", "tkt_bottom", "tkt_bear", "tkt_bull"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


tweezers_and_kangaroo_tail.__doc__ = """
Name:
    Tweezers And Kangaroo Tail

Description:
    Identify paired wicks and isolated reversal tails with room to the preceding swing.

Sources:
    Tweezers and Kangaroo Tail by LonesomeTheBlue, Pine v4, revision 184427 (MPL-2.0).
    https://www.tradingview.com/script/EpnYFobI-Tweezers-and-Kangaroo-Tail/

Formula:
    Search back up to limit candles for an extreme wick within a 1.5 size ratio and 20 percent
    level distance. Stop at an intervening breach or missing wick. Require a kangaroo body
    inside the previous range, wick at least three bodies and twice average upper wick, and a
    swing over five Wilder ATR 50 units spanning more than eight bars.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Paired upper wicks. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 5.
    - limit (int): Maximum event age in bars. Default is 12.
    - span (int): Secondary lookback. Default is 20.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tkt_top, tkt_bottom, tkt_bear, tkt_bull. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    tkt_top:
        Paired upper wicks.
    tkt_bottom:
        Paired lower wicks.
    tkt_bear:
        Confirmed long upper tail.
    tkt_bull:
        Confirmed long lower tail.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tkt_top', 'tkt_bottom', 'tkt_bear', 'tkt_bull']] = bta.tweezers_and_kangaroo_tail(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.tweezers_and_kangaroo_tail(df['open'], df['high'], df['low'], df['close'])
    feature = result['tkt_top']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.tweezers_and_kangaroo_tail(length=7, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("tweezers_and_kangaroo_tail", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(tweezers_and_kangaroo_tail)


if __name__ == "__main__":
    test()
