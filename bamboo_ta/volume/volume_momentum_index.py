"""Closed-candle Volume Momentum Index calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._chart_windows import choose, full_high
from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_momentum_index(
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    smoothing: int = 5,
    window: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Adjust normalized momentum by bounded directional volume, normalize against the absolute peak and smooth twice."""
    positive(length=length, smoothing=smoothing, window=window)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    change = close - close.shift(length)
    momentum = ratio(change, np.maximum(ema(abs(change), length), 1e-07))
    pressure = choose(close > close.shift(), 1, choose(close < close.shift(), -1, 0)) * ratio(
        volume, np.maximum(ema(volume, length), 1e-07)
    )
    raw = ema(momentum * (1 + 0.75 * ratio(pressure, 1 + abs(pressure))), smoothing)
    scaled = 100 * ratio(raw, np.maximum(full_high(abs(raw), window), 1e-07))
    value = ema(ema(scaled, smoothing), smoothing)
    signal = ema(value, 9)
    result = pd.DataFrame({"vmi_value": value, "vmi_signal": signal}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_momentum_index.__doc__ = """
Name:
    Volume Momentum Index

Description:
    Adjust normalized momentum by bounded directional volume, normalize against the absolute
    peak and smooth twice.

Sources:
    Volume Momentum Index [SMRT Algo] by SMRTAlgo, Pine v6, revision 181727 (MPL-2.0).
    https://www.tradingview.com/script/CRjjTHRA/

Formula:
    change = close - close.shift(length)
    momentum = ratio(change, np.maximum(ema(abs(change), length), 1e-07))
    pressure = choose(close > close.shift(), 1, choose(close < close.shift(), -1, 0)) *
    ratio(volume, np.maximum(ema(volume, length), 1e-07))
    raw = ema(momentum * (1 + 0.75 * ratio(pressure, 1 + abs(pressure))), smoothing)
    scaled = 100 * ratio(raw, np.maximum(full_high(abs(raw), window), 1e-07))
    value = ema(ema(scaled, smoothing), smoothing)
    signal = ema(value, 9)

Availability:
    EMA seeds use the first complete window. Closed candles only. Leading missing bars on the deterministic baseline: vmi_value=88, vmi_signal=96.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Adjust normalized momentum by bounded directional volume, normalize against the absolute
    peak and smooth twice. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 5.
    - window (int): Window in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vmi_value, vmi_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vmi_value:
        Value of value on the current candle.
    vmi_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vmi_value', 'vmi_signal']] = bta.volume_momentum_index(df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_momentum_index(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_momentum_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_momentum_index)


if __name__ == "__main__":
    test()
