"""Multi band breakout on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, highest, lowest
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def multi_band_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    window: int = 40,
    smooth: int = 40,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth ATR-expanded price extremes and require the band to reach a prior extreme when its center crosses the signal."""
    positive(length=length)
    positive(window=window)
    positive(smooth=smooth)
    bounded(multiplier, 0)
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
    distance = multiplier * chart_atr(high, low, close, length)
    upper = ema(highest(high, length) + distance, length)
    lower = ema(lowest(low, length) - distance, length)
    center = (upper + lower) / 2
    signal = ema(center, smooth)
    bull = cross_up(center - signal) & (upper >= lag(highest(upper, window))) & (close > signal)
    bear = cross_up(signal - center) & (lower <= lag(lowest(lower, window))) & (close < signal)
    table = pd.DataFrame(
        {
            "multi_band_breakout_upper": upper,
            "multi_band_breakout_lower": lower,
            "multi_band_breakout_center": center,
            "multi_band_breakout_signal": signal,
            "multi_band_breakout_bull": bull.astype(int),
            "multi_band_breakout_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


multi_band_breakout.__doc__ = """
Name:
    Multi Band Breakout

Description:
    Smooth ATR-expanded price extremes and require the band to reach a prior extreme
    when its center crosses the signal.

Sources:
    Multi-Band Breakout Indicator by LeafAlgo, Pine v5, revision 1155 (MPL-2.0).
    https://www.tradingview.com/script/6KCUXygZ-Multi-Band-Breakout-Indicator/

Formula:
    distance = multiplier * chart_atr(high, low, close, length)
    upper = ema(highest(high, length) + distance, length)
    lower = ema(lowest(low, length) - distance, length)
    center = (upper + lower) / 2
    signal = ema(center, smooth)
    bull = cross_up(center - signal) & (upper >= lag(highest(upper, window))) & (close >
    signal)
    bear = cross_up(signal - center) & (lower <= lag(lowest(lower, window))) & (close <
    signal)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=13, lower=13, center=13, signal=13.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Smooth ATR-expanded price extremes and require the band to reach a prior extreme
    when its center crosses the signal.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - window (int): Window in bars. Positive integer. Default is 40.
    - smooth (int): Smooth in bars. Positive integer. Default is 40.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns multi_band_breakout_upper, multi_band_breakout_lower, multi_band_breakout_center, multi_band_breakout_signal, multi_band_breakout_bull, multi_band_breakout_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    multi_band_breakout_upper:
        Current value of ema(highest(high, length) + distance, length).
    multi_band_breakout_lower:
        Current value of ema(lowest(low, length) - distance, length).
    multi_band_breakout_center:
        Current value of (upper + lower) / 2.
    multi_band_breakout_signal:
        Current value of ema(center, smooth).
    multi_band_breakout_bull:
        1 when true, otherwise 0. cross_up(center - signal) & (upper >=
        lag(highest(upper, window))) & (close > signal).
    multi_band_breakout_bear:
        1 when true, otherwise 0. cross_up(signal - center) & (lower <=
        lag(lowest(lower, window))) & (close < signal).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['multi_band_breakout_upper', 'multi_band_breakout_lower', 'multi_band_breakout_center', 'multi_band_breakout_signal', 'multi_band_breakout_bull', 'multi_band_breakout_bear']] = bta.multi_band_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.multi_band_breakout(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("multi_band_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(multi_band_breakout)


if __name__ == "__main__":
    test()
