"""Closed-candle Accelerator Oscillator Plus calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def accelerator_oscillator_plus(
    close: pd.Series,
    fast: int = 5,
    slow: int = 34,
    signal: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the four source and signal smoothing pairs. The first suffix selects the spread method and the second the signal. The default EMA pair is the MACD histogram."""
    positive(fast=fast, slow=slow, signal=signal)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    exponential = ema(close, fast) - ema(close, slow)
    simple = mean(close, fast) - mean(close, slow)
    ema_ema = exponential - ema(exponential, signal)
    ema_sma = exponential - mean(exponential, signal)
    sma_ema = simple - ema(simple, signal)
    sma_sma = simple - mean(simple, signal)
    result = pd.DataFrame(
        {
            "acop_ema_ema": ema_ema,
            "acop_ema_sma": ema_sma,
            "acop_sma_ema": sma_ema,
            "acop_sma_sma": sma_sma,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


accelerator_oscillator_plus.__doc__ = """
Name:
    Accelerator Oscillator Plus

Description:
    Compare the four source and signal smoothing pairs. The first suffix selects the spread
    method and the second the signal. The default EMA pair is the MACD histogram.

Sources:
    Accelerator Oscillator Plus by racer8, Pine v4, revision 209315 (MPL-2.0).
    https://www.tradingview.com/script/aEvv2YLL/

Formula:
    exponential = ema(close, fast) - ema(close, slow)
    simple = mean(close, fast) - mean(close, slow)
    ema_ema = exponential - ema(exponential, signal)
    ema_sma = exponential - mean(exponential, signal)
    sma_ema = simple - ema(simple, signal)
    sma_sma = simple - mean(simple, signal)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: acop_ema_ema=0, acop_ema_sma=4, acop_sma_ema=33, acop_sma_sma=37.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare the four source and signal smoothing pairs. Read the current row before applying
    any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 5.
    - slow (int): Slow in bars. Default is 34.
    - signal (int): Signal in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns acop_ema_ema, acop_ema_sma, acop_sma_ema, acop_sma_sma.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    acop_ema_ema:
        Value of ema ema on the current candle.
    acop_ema_sma:
        Value of ema sma on the current candle.
    acop_sma_ema:
        Value of sma ema on the current candle.
    acop_sma_sma:
        Value of sma sma on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['acop_ema_ema', 'acop_ema_sma', 'acop_sma_ema', 'acop_sma_sma']] = bta.accelerator_oscillator_plus(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.accelerator_oscillator_plus(fast=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("accelerator_oscillator_plus", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(accelerator_oscillator_plus)


if __name__ == "__main__":
    test()
