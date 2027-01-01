"""Bamboo TA calculations for detrended synthetic price."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import (
    get_offset,
    verify_series,
    resolve_fillna,
    apply_offset_and_fill,
    calculate_ema,
)


def detrended_synthetic_price(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Detrended Synthetic Price (DSP)."""
    length = int(length) if length and length > 0 else 14
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    ema_value = calculate_ema(close, span=length)
    dsp = close - ema_value

    dsp.name = f"{prefix}DSP_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(dsp, offset=offset, fillna=fill_value)


detrended_synthetic_price.__doc__ = """
Name:
    Detrended Synthetic Price (DSP)

Description:
    Detrended Synthetic Price subtracts an EMA of the closing price from the
    close itself, effectively removing the dominant trend component and
    isolating the shorter-term cyclical oscillation. The result oscillates
    around zero, making it easy to identify periodic, repeating patterns in
    price movement without the distortion of a rising or falling trend.

    Key Features:
    - Strips trend by subtracting EMA, exposing the cycle beneath price
    - Output oscillates around zero; positive = price above trend, negative = below
    - Simple, low-lag construction suitable for short-cycle detection
    - Works best when combined with a cycle-period estimator to tune `length`

More info:
    Cycle Analytics for Traders by John F. Ehlers
    https://www.mesasoftware.com/papers/TheInverseFisherTransform.pdf

Formula:
    EMA = Exponential Moving Average(close, length)
    DSP = close - EMA

Sources:
    Bamboo TA implementation in bamboo_ta.cycles.detrended_synthetic_price. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in DSP_14 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pd.Series): Close prices.
    - length (int): EMA lookback period. Default is 14.
    - offset (int): How many periods to offset the result. Default is 0.
    - fillna (bool | float | str | None): Value to fill NaN. Default is None.
    - prefix (str): Prefix for column names. Default is "".

Returns:
    pd.Series: Series named ``DSP_{length}`` (for example ``DSP_14``), or
    ``{prefix}_DSP_{length}`` when a prefix is supplied.

Column meaning + practical usage:
    DSP_{length}:
        The detrended value of close relative to its EMA trend.
        - Values above 0 indicate price is trading above its EMA (upward
          deviation within the cycle).
        - Values below 0 indicate price is trading below its EMA (downward
          deviation within the cycle).
        - Zero crossings act as cycle midpoint signals.
        - Peaks and troughs in DSP identify potential cycle turning points.
        - Combine with Even Better SineWave (EBSW) to confirm cycle phase.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['DSP_14'] = bta.detrended_synthetic_price(df['close'], length=14)

    # Method 2: Named variable, then assign
    dsp = bta.detrended_synthetic_price(df['close'], length=14)
    df['dsp'] = dsp

    # Method 3: Custom prefix
    dsp = bta.detrended_synthetic_price(df['close'], length=14, prefix='my')
    df['my_dsp'] = dsp  # column name will be my_DSP_14

    # Method 4: Accessor
    df['DSP_14'] = df.bta.detrended_synthetic_price(length=14)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("detrended_synthetic_price", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")
"""


def test():
    """
    Test function for the detrended_synthetic_price indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["detrended_synthetic_price"])


if __name__ == "__main__":
    test()
