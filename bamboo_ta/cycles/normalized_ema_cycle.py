"""Closed-candle Normalized Ema Cycle calculation."""

import pandas as pd

from bamboo_ta._chart_windows import full_high, full_low
from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import ema, hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def normalized_ema_cycle(
    open_: pd.Series,
    close: pd.Series,
    length: int = 6,
    fast: int = 6,
    slow: int = 16,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize the EMA gap against its previous range and combine oscillator or price crosses with Hull slope."""
    positive(length=length, fast=fast, slow=slow)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    spread = ema(close, fast) - ema(close, slow)
    floor = full_low(spread.shift(), length)
    value = 100 * ratio(spread - floor, full_high(spread.shift(), length) - floor)
    line = open_ + value / 100
    smooth = hull(value, 3)
    bull = (
        cross_up(value - 25) & (spread > spread.shift())
        | cross_up(close - line) & (line > line.shift())
    ) & (smooth >= smooth.shift())
    bear = (
        cross_down(value - 75) & (spread < spread.shift())
        | cross_down(close - line) & (line < line.shift())
    ) & (smooth < smooth.shift())
    result = pd.DataFrame(
        {"nec_value": value, "nec_bull": bull.astype(int), "nec_bear": bear.astype(int)},
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


normalized_ema_cycle.__doc__ = """
Name:
    Normalized Ema Cycle

Description:
    Normalize the EMA gap against its previous range and combine oscillator or price crosses
    with Hull slope.

Sources:
    Normalized EMA Cycle (NEC) by RWCS_LTD, Pine v6, revision 202436 (MPL-2.0).
    https://www.tradingview.com/script/UFGh4yn1/

Formula:
    spread = ema(close, fast) - ema(close, slow)
    floor = full_low(spread.shift(), length)
    value = 100 * ratio(spread - floor, full_high(spread.shift(), length) - floor)
    line = open_ + value / 100
    smooth = hull(value, 3)
    bull = (cross_up(value - 25) & (spread > spread.shift()) | cross_up(close - line) & (line
    > line.shift())) & (smooth >= smooth.shift())
    bear = (cross_down(value - 75) & (spread < spread.shift()) | cross_down(close - line) &
    (line < line.shift())) & (smooth < smooth.shift())

Availability:
    EMA seeds use the first complete window. Closed candles only. Leading missing bars on the deterministic baseline: nec_value=21, nec_bull=0, nec_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Normalize the EMA gap against its previous range and combine oscillator or price crosses
    with Hull slope. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 6.
    - fast (int): Fast in bars. Default is 6.
    - slow (int): Slow in bars. Default is 16.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns nec_value, nec_bull, nec_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    nec_value:
        Value of value on the current candle.
    nec_bull:
        Event flag for bull (1 when true, otherwise 0).
    nec_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['nec_value', 'nec_bull', 'nec_bear']] = bta.normalized_ema_cycle(df['open'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.normalized_ema_cycle(length=8, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("normalized_ema_cycle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(normalized_ema_cycle)


if __name__ == "__main__":
    test()
