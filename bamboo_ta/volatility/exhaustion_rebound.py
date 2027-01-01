"""Closed-candle Exhaustion Rebound calculation."""

import pandas as pd

from bamboo_ta._chart_windows import full_high, full_low
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def exhaustion_rebound(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    smoothing: int = 34,
    window: int = 55,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine prior ATR-adjusted low extremes with lagged volatility. Preserve the chart zero seeds and scaled rebound."""
    positive(length=length, smoothing=smoothing, window=window)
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
    scale = mean(chart_atr(high, low, close, length), smoothing).fillna(0.0)
    ceiling = full_high(low - 2 * scale, 13).fillna(0)
    floor = full_low(low + 2 * scale, 50).fillna(0)
    base = ((ceiling + floor).shift() * 0.264).fillna(0.0)
    rebound = (mean(base, window).fillna(0.0) + scale.shift() * 0.5).fillna(0.0)
    scaled = rebound * 0.86
    result = pd.DataFrame({"erb_rebound": rebound, "erb_scaled": scaled}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


exhaustion_rebound.__doc__ = """
Name:
    Exhaustion Rebound

Description:
    Combine prior ATR-adjusted low extremes with lagged volatility. Preserve the chart zero
    seeds and scaled rebound.

Sources:
    Exhaustion Zone [by rukich] by rukich, Pine v6, revision 173243 (MPL-2.0).
    https://www.tradingview.com/script/4xm3kbFZ/

Formula:
    scale = mean(chart_atr(high, low, close, length), smoothing).fillna(0.0)
    ceiling = full_high(low - 2 * scale, 13).fillna(0)
    floor = full_low(low + 2 * scale, 50).fillna(0)
    base = ((ceiling + floor).shift() * 0.264).fillna(0.0)
    rebound = (mean(base, window).fillna(0.0) + scale.shift() * 0.5).fillna(0.0)
    scaled = rebound * 0.86

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: erb_rebound=0, erb_scaled=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Combine prior ATR-adjusted low extremes with lagged volatility. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 34.
    - window (int): Window in bars. Default is 55.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns erb_rebound, erb_scaled.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    erb_rebound:
        Value of rebound on the current candle.
    erb_scaled:
        Value of scaled on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['erb_rebound', 'erb_scaled']] = bta.exhaustion_rebound(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.exhaustion_rebound(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exhaustion_rebound", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(exhaustion_rebound)


if __name__ == "__main__":
    test()
