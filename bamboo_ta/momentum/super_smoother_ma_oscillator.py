"""Closed-candle Super Smoother MA Oscillator calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def super_smoother_ma_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 5,
    fast: int = 20,
    slow: int = 50,
    signal: int = 25,
    threshold: float = 0.03,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Filter closing prices before calculating an exponential spread and volatility-gated crosses."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    positive(signal=signal)
    bounded(threshold, 0)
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
    angle = 1.414 * 3.14159 / length
    b = 2 * np.exp(-angle) * np.cos(angle)
    d = -np.exp(-2 * angle)
    a = (1 - b - d) / 2
    track = []
    y = z = 0.0
    for x in close + close.shift().fillna(0):
        y, z = a * x + b * y + d * z, y
        track.append(y)
        if np.isnan(y):
            y = 0.0
    price = pd.Series(track, index=close.index)
    x = ema(price, fast) - ema(price, slow)
    line = ema(x, signal)
    gap = x - line
    limit = threshold * chart_atr(high, low, close, 20)
    values = x, line, gap, cross_up(gap) & (gap > limit), cross_down(gap) & (-gap > limit)
    result = pd.DataFrame(
        dict(
            zip(
                ["ssmo_value", "ssmo_signal", "ssmo_hist", "ssmo_buy", "ssmo_sell"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["ssmo_buy", "ssmo_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


super_smoother_ma_oscillator.__doc__ = """
Name:
    Super Smoother MA Oscillator

Description:
    Filter closing prices before calculating an exponential spread and volatility-gated
    crosses.

Sources:
    SuperSmoother MA Oscillator by BOSWaves, Pine v6, revision 213722 (MPL-2.0).
    https://www.tradingview.com/script/e8DZtqQL-SuperSmoother-MA-Oscillator/

Formula:
    Use the two-pole filter with zero initial history and the source constant 1.414 times
    3.14159. Subtract the slow EMA from the fast one from bar one. Require a spread above
    threshold times Wilder ATR 20 on the crossing bar.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Filtered spread. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 5.
    - fast (int): Short window. Default is 20.
    - slow (int): Long window. Default is 50.
    - signal (int): Signal smoothing period. Default is 25.
    - threshold (float): Non-negative signal boundary. Default is 0.03.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ssmo_value, ssmo_signal, ssmo_hist, ssmo_buy, ssmo_sell. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    ssmo_value:
        Filtered spread.
    ssmo_signal:
        EMA of spread.
    ssmo_hist:
        Oscillator minus signal.
    ssmo_buy:
        Upward cross exceeding minimum distance.
    ssmo_sell:
        Downward cross exceeding minimum distance.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ssmo_value', 'ssmo_signal', 'ssmo_hist', 'ssmo_buy', 'ssmo_sell']] = bta.super_smoother_ma_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.super_smoother_ma_oscillator(df['high'], df['low'], df['close'])
    feature = result['ssmo_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.super_smoother_ma_oscillator(length=7, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("super_smoother_ma_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(super_smoother_ma_oscillator)


if __name__ == "__main__":
    test()
