"""Goertzel for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def goertzel(
    close: pd.Series,
    period: int = 20,
    length: int = 40,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure one frequency in a trailing block. Compare power at different cycle periods using equal block lengths."""
    positive(period=period, length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Like the Pine loop, consume lags 1 through length in that order.
    angle = 2 * np.pi / period
    # The source excludes the current close. The closed form is a single DFT projection.
    lags = np.arange(length if length < len(close) else 0, 0, -1, dtype=float) * angle

    def project(weights: np.ndarray) -> pd.Series:
        if length >= len(close):
            return pd.Series(np.nan, index=close.index)
        blocks = np.lib.stride_tricks.sliding_window_view(close.to_numpy()[:-1], length)
        return pd.Series(
            np.r_[np.full(length, np.nan), np.vecdot(blocks, weights[::-1])], index=close.index
        )

    real = project(np.cos(lags))
    quad = project(np.sin(lags)) if period > 2 else real * 0
    values = real, quad, real**2 + quad**2, 2 * np.pi * np.arctan(ratio(real, quad))
    result = pd.DataFrame(
        dict(
            zip(
                ["goertzel_real", "goertzel_quadrature", "goertzel_power", "goertzel_theta"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


goertzel.__doc__ = """
Name:
    Goertzel

Description:
    Measure one frequency in a trailing block. Compare power at different cycle periods using
    equal block lengths.

Sources:
    FUNCTION: Goertzel algorithm / filter -- Calculate DFT of a specific frequency bin by yatrader2, Pine v4, revision 218673 (MPL-2.0).
    https://www.tradingview.com/script/iUcvfxlC-FUNCTION-Goertzel-algorithm-DFT-of-a-specific-frequency-bin/

Formula:
    Like the Pine loop, consume lags 1 through length in that order. Rotate the last two
    resonator states to form the two components. First result is on bar length plus one.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    In-phase projection. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - period (int): Cycle period in bars. Default is 20.
    - length (int): Primary observation window or period. Default is 40.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns goertzel_real, goertzel_quadrature, goertzel_power, goertzel_theta.
    Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    goertzel_real:
        In-phase projection.
    goertzel_quadrature:
        Quadrature projection.
    goertzel_power:
        Squared amplitude.
    goertzel_theta:
        Source convention of two pi times atan(real/quadrature), undefined at zero denominator.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['goertzel_real', 'goertzel_quadrature', 'goertzel_power', 'goertzel_theta']] = bta.goertzel(df['close'])

    # Method 2: Inspect one output
    result = bta.goertzel(df['close'])
    feature = result['goertzel_real']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.goertzel(period=15, length=45, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("goertzel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(goertzel)


if __name__ == "__main__":
    test()
