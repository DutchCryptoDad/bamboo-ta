"""Closed-candle Jkk Ranging Filter calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def jkk_ranging_filter(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 30,
    slow: int = 200,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure absolute EMA separation in chart ATR units. Lower readings indicate closer averages."""
    positive(fast=fast, slow=slow, atr_length=atr_length)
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
    distance = abs(ema(close, fast) - ema(close, slow))
    unit = chart_atr(high, low, close, atr_length)
    relative = ratio(distance, unit)
    result = pd.DataFrame(
        {"jkk_distance": distance, "jkk_unit": unit, "jkk_relative": relative}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


jkk_ranging_filter.__doc__ = """
Name:
    Jkk Ranging Filter

Description:
    Measure absolute EMA separation in chart ATR units. Lower readings indicate closer
    averages.

Sources:
    JKK - Ranging Filter by piyanats, Pine v4, revision 182580 (MPL-2.0).
    https://www.tradingview.com/script/DC9QaTrn/

Formula:
    distance = abs(ema(close, fast) - ema(close, slow))
    unit = chart_atr(high, low, close, atr_length)
    relative = ratio(distance, unit)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: jkk_distance=0, jkk_unit=13, jkk_relative=13.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure absolute EMA separation in chart ATR units. Read the current row before applying
    any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 30.
    - slow (int): Slow in bars. Default is 200.
    - atr_length (int): Atr length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns jkk_distance, jkk_unit, jkk_relative.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    jkk_distance:
        Value of distance on the current candle.
    jkk_unit:
        Value of unit on the current candle.
    jkk_relative:
        Value of relative on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['jkk_distance', 'jkk_unit', 'jkk_relative']] = bta.jkk_ranging_filter(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.jkk_ranging_filter(fast=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jkk_ranging_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(jkk_ranging_filter)


if __name__ == "__main__":
    test()
