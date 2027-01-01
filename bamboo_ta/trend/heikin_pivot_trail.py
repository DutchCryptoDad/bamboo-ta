"""Closed-candle Heikin Pivot Trail calculation."""

import pandas as pd

from bamboo_ta._chart_windows import ha_start, ha_stop
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def heikin_pivot_trail(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    depth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Capture swing extremes on Heikin Ashi changes and trail the prior confirmed level, with zero initialization."""
    positive(depth=depth)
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
    price = (open_ + high + low + close) / 4
    start = ha_start(open_, close, price)
    peak = (
        high.rolling(depth).max().where((price.shift() > start.shift()) & (price < start)).ffill()
    )
    floor = (
        low.rolling(depth).min().where((price.shift() < start.shift()) & (price > start)).ffill()
    )
    raw_stop = ha_stop(close, peak, floor)
    stop = raw_stop.mask(raw_stop <= 0, raw_stop.shift())
    result = pd.DataFrame(
        {"hpt_peak": peak, "hpt_floor": floor, "hpt_stop": stop}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


heikin_pivot_trail.__doc__ = """
Name:
    Heikin Pivot Trail

Description:
    Capture swing extremes on Heikin Ashi changes and trail the prior confirmed level, with
    zero initialization.

Sources:
    Heiken Ashi Pivot Breakout Trailing Stop by SparkyFlary, Pine v4, revision 203759 (MPL-2.0).
    https://www.tradingview.com/script/VQrl5t5w/

Formula:
    price = (open_ + high + low + close) / 4
    start = ha_start(open_, close, price)
    peak = high.rolling(depth).max().where((price.shift() > start.shift()) & (price <
    start)).ffill()
    floor = low.rolling(depth).min().where((price.shift() < start.shift()) & (price >
    start)).ffill()
    raw_stop = ha_stop(close, peak, floor)
    stop = raw_stop.mask(raw_stop <= 0,raw_stop.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: hpt_peak=11, hpt_floor=26, hpt_stop=27.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Capture swing extremes on Heikin Ashi changes and trail the prior confirmed level, with
    zero initialization. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - depth (int): Depth in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hpt_peak, hpt_floor, hpt_stop.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hpt_peak:
        Value of peak on the current candle.
    hpt_floor:
        Value of floor on the current candle.
    hpt_stop:
        Value of stop on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hpt_peak', 'hpt_floor', 'hpt_stop']] = bta.heikin_pivot_trail(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.heikin_pivot_trail(depth=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("heikin_pivot_trail", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(heikin_pivot_trail)


if __name__ == "__main__":
    test()
