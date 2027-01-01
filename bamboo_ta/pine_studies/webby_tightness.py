"""Webby tightness on closed candles."""

import pandas as pd
from numpy import maximum

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def webby_tightness(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    smooth: int = 5,
    window: int = 251,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare three long and three short Wilder ranges with a bounded difference ratio. Positive values mean short-term compression."""
    positive(smooth=smooth)
    positive(window=window)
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
    quick = (
        chart_atr(high, low, close, 3)
        + chart_atr(high, low, close, 5)
        + chart_atr(high, low, close, 8)
    ) / 3
    slow = (
        chart_atr(high, low, close, 55)
        + chart_atr(high, low, close, 89)
        + chart_atr(high, low, close, 144)
    ) / 3
    score = ratio(slow - quick, maximum(slow, quick))
    signal = ema(score, smooth)
    peak = highest(score, window)
    floor = lowest(score, window)
    table = pd.DataFrame(
        {
            "webby_tightness_score": score,
            "webby_tightness_signal": signal,
            "webby_tightness_peak": peak,
            "webby_tightness_floor": floor,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


webby_tightness.__doc__ = """
Name:
    Webby Tightness

Description:
    Compare three long and three short Wilder ranges with a bounded difference ratio.
    Positive values mean short-term compression.

Sources:
    Webby's Tight Indicator by Amphibiantrading, Pine v5, revision 1195 (MPL-2.0).
    https://www.tradingview.com/script/YaNSPhOj-Webby-s-Tight-Indicator/

Formula:
    quick = (chart_atr(high, low, close, 3) + chart_atr(high, low, close, 5) +
    chart_atr(high, low, close, 8)) / 3
    slow = (chart_atr(high, low, close, 55) + chart_atr(high, low, close, 89) +
    chart_atr(high, low, close, 144)) / 3
    score = ratio(slow - quick, maximum(slow, quick))
    signal = ema(score, smooth)
    peak = highest(score, window)
    floor = lowest(score, window)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    score=143, signal=143, peak=143, floor=143.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare three long and three short Wilder ranges with a bounded difference ratio.
    Positive values mean short-term compression.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - smooth (int): Smooth in bars. Positive integer. Default is 5.
    - window (int): Window in bars. Positive integer. Default is 251.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns webby_tightness_score, webby_tightness_signal, webby_tightness_peak, webby_tightness_floor.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    webby_tightness_score:
        Current value of ratio(slow - quick, maximum(slow, quick)).
    webby_tightness_signal:
        Current value of ema(score, smooth).
    webby_tightness_peak:
        Current value of highest(score, window).
    webby_tightness_floor:
        Current value of lowest(score, window).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['webby_tightness_score', 'webby_tightness_signal', 'webby_tightness_peak', 'webby_tightness_floor']] = bta.webby_tightness(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.webby_tightness(smooth=6, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("webby_tightness", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(webby_tightness)


if __name__ == "__main__":
    test()
