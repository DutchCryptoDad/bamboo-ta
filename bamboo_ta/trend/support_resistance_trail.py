"""Closed-candle Support Resistance Trail calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose, ratchet, trend_side
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def support_resistance_trail(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Ratchet the last rolling low and high until breached and select the active side. Initial direction is positive."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    floor = low.where(low <= lowest(low, length)).ffill()
    peak = high.where(high >= highest(high, length)).ffill()
    support = ratchet(close, floor)
    resistance = -ratchet(-close, -peak)
    direction = trend_side(close, support, resistance)
    line = choose(direction > 0, support, resistance)
    result = pd.DataFrame(
        {
            "srt_support": support,
            "srt_resistance": resistance,
            "srt_direction": direction.astype(int),
            "srt_line": line,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


support_resistance_trail.__doc__ = """
Name:
    Support Resistance Trail

Description:
    Ratchet the last rolling low and high until breached and select the active side. Initial
    direction is positive.

Sources:
    R/S trend by RafaelZioni, Pine v4, revision 200733 (MPL-2.0).
    https://www.tradingview.com/script/Smrsq2cs/

Formula:
    floor = low.where(low <= lowest(low, length)).ffill()
    peak = high.where(high >= highest(high, length)).ffill()
    support = ratchet(close, floor)
    resistance = -ratchet(-close, -peak)
    direction = trend_side(close, support, resistance)
    line = choose(direction > 0, support, resistance)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: srt_support=0, srt_resistance=0, srt_direction=0, srt_line=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Ratchet the last rolling low and high until breached and select the active side. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns srt_support, srt_resistance, srt_direction, srt_line.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    srt_support:
        Value of support on the current candle.
    srt_resistance:
        Value of resistance on the current candle.
    srt_direction:
        Signed state for direction.
    srt_line:
        Value of line on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['srt_support', 'srt_resistance', 'srt_direction', 'srt_line']] = bta.support_resistance_trail(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.support_resistance_trail(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("support_resistance_trail", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(support_resistance_trail)


if __name__ == "__main__":
    test()
