"""Closed-candle Delta RSI Oscillator calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def delta_rsi_oscillator(
    close: pd.Series,
    length: int = 21,
    window_size: int = 21,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate a local RSI derivative and residual error without evaluating trades."""
    positive(length=length)
    positive(window_size=window_size)
    positive(signal=signal)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    if window_size < 3:
        raise ValueError("window_size must be at least three")
    x = rsi(close, length)
    rate = np.full(len(x), np.nan)
    error = rate.copy()
    if len(x) >= window_size:
        t = np.arange(window_size, dtype=float) - (window_size - 1)
        design = np.column_stack([np.ones(window_size), t, t * t])
        inverse = np.linalg.pinv(design)
        blocks = np.lib.stride_tricks.sliding_window_view(x.to_numpy(), window_size)
        for i in range(0, len(blocks), 256):
            block = blocks[i : i + 256]
            coef = np.vecdot(block[:, None, :], inverse)
            pos = slice(i + window_size - 1, i + window_size - 1 + len(block))
            rate[pos] = coef[:, 1]
            scale = block.mean(axis=1)
            rms = np.sqrt(((block - np.vecdot(coef[:, None, :], design)) ** 2).mean(axis=1))
            error[pos] = np.divide(rms, scale, out=np.full_like(scale, np.nan), where=scale != 0)
    line = pd.Series(rate, index=x.index)
    values = line, error, ema(line, signal), cross_up(line), cross_down(line)
    result = pd.DataFrame(
        dict(
            zip(["drs_rate", "drs_error", "drs_signal", "drs_up", "drs_down"], values, strict=True)
        ),
        index=close.index,
    )
    for label in ["drs_up", "drs_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


delta_rsi_oscillator.__doc__ = """
Name:
    Delta RSI Oscillator

Description:
    Estimate a local RSI derivative and residual error without evaluating trades.

Sources:
    Delta-RSI Oscillator Strategy by tbtkg, Pine v4, revision 225427 (MPL-2.0).
    https://www.tradingview.com/script/oIHW2xG2-Delta-RSI-Oscillator-Strategy/

Formula:
    Fit a quadratic to each full window of Wilder RSI values. Evaluate its derivative at the
    right endpoint and divide residual RMS by mean RSI. Smooth the derivative with an EMA and
    report zero crosses. The optional strategy error filter is excluded.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Endpoint slope. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 21.
    - window_size (int): Window size period. Default is 21.
    - signal (int): Signal smoothing period. Default is 9.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns drs_rate, drs_error, drs_signal, drs_up, drs_down. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    drs_rate:
        Endpoint slope.
    drs_error:
        Relative fit error.
    drs_signal:
        EMA of slope.
    drs_up:
        Positive zero crossing.
    drs_down:
        Negative zero crossing.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['drs_rate', 'drs_error', 'drs_signal', 'drs_up', 'drs_down']] = bta.delta_rsi_oscillator(df['close'])

    # Method 2: Inspect one output
    result = bta.delta_rsi_oscillator(df['close'])
    feature = result['drs_rate']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.delta_rsi_oscillator(length=23, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("delta_rsi_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(delta_rsi_oscillator)


if __name__ == "__main__":
    test()
