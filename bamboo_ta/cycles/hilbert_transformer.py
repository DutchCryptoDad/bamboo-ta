"""Hilbert Transformer for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hilbert_transformer(
    close: pd.Series,
    lowpass: int = 20,
    highpass: int = 48,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track in-phase and smoothed quadrature components of the filtered price."""
    positive(lowpass=lowpass, highpass=highpass)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Apply a two-pole high-pass then the source low-pass.
    angle = 0.707 * 2 * np.pi / highpass
    alpha = (np.cos(angle) + np.sin(angle) - 1) / np.cos(angle)

    def filter_pair(source: pd.Series, feed: float, first: float, second: float) -> pd.Series:
        history = []
        last = prior = 0.0
        for sample in source:
            value = feed * sample + first * last + second * prior
            history.append(value)
            prior, last = last, 0.0 if pd.isna(value) else value
        return pd.Series(history, index=source.index)

    def smooth_pair(source: pd.Series, span: int, constant: float) -> pd.Series:
        decay = np.exp(-1.414 * constant / span)
        first = 2 * decay * np.cos(1.414 * np.pi / span)
        return filter_pair(
            source + source.shift().fillna(0), (1 - first + decay**2) / 2, first, -(decay**2)
        )

    def normalize_peak(source: pd.Series) -> pd.Series:
        peak = 0.0
        peaks = []
        for sample in source:
            peak = max(0.991 * peak, abs(sample))
            peaks.append(peak)
        return ratio(source, pd.Series(peaks, index=source.index))

    filtered = filter_pair(
        close.diff().diff(), (1 - alpha / 2) ** 2, 2 * (1 - alpha), -((1 - alpha) ** 2)
    )
    real = normalize_peak(smooth_pair(filtered, lowpass, 3.14155926))
    quadrature = normalize_peak(real - real.shift().fillna(0))
    values = real, smooth_pair(quadrature, 10, 3.1415926)
    result = pd.DataFrame(dict(zip(["ht_real", "ht_imag"], values, strict=True)), index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hilbert_transformer.__doc__ = """
Name:
    Hilbert Transformer

Description:
    Track in-phase and smoothed quadrature components of the filtered price.

Sources:
    Hilbert Transformer Indicator by vsov, Pine v4, revision 178731 (MPL-2.0).
    https://www.tradingview.com/script/9kvtGe5F-Hilbert-Transformer-Indicator-by-J-Ehlers/

Formula:
    Apply a two-pole high-pass then the source low-pass. Divide by the decaying peak,
    differentiate, normalize again and smooth over ten bars. Missing previous filter states
    contribute zero. Two prior closes are required.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Normalized filtered price. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - lowpass (int): Low-pass period. Default is 20.
    - highpass (int): High-pass period. Default is 48.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ht_real, ht_imag. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    ht_real:
        Normalized filtered price.
    ht_imag:
        Smoothed normalized first difference.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ht_real', 'ht_imag']] = bta.hilbert_transformer(df['close'])

    # Method 2: Inspect one output
    result = bta.hilbert_transformer(df['close'])
    feature = result['ht_real']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.hilbert_transformer(lowpass=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hilbert_transformer", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hilbert_transformer)


if __name__ == "__main__":
    test()
