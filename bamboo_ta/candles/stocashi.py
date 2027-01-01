"""Stocashi for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import ratio, rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stocashi(
    close: pd.Series,
    length: int = 14,
    window: int = 14,
    smooth: int = 8,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Represent stochastic RSI as synthetic candles for oscillator analysis only."""
    positive(length=length, window=window, smooth=smooth, signal=signal)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Center smoothed stochastic RSI at zero, average K and D for the close and lag it for the open.
    strength = rsi(close, length)
    floor = lowest(strength, window)
    k = mean(100 * ratio(strength - floor, highest(strength, window) - floor), smooth) - 50
    end = (k + mean(k, signal)) / 2
    start = end.shift()
    values = (
        start,
        np.maximum(k, np.maximum(start, end)),
        np.minimum(k, np.minimum(start, end)),
        end,
    )
    result = pd.DataFrame(
        dict(zip(["stca_open", "stca_high", "stca_low", "stca_close"], values, strict=True)),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


stocashi.__doc__ = """
Name:
    Stocashi

Description:
    Represent stochastic RSI as synthetic candles for oscillator analysis only.

Sources:
    "The Stocashi" - Stochastic RSI + Heikin-Ashi by CoffeeshopCrypto, Pine v5, revision 1977 (MPL-2.0).
    https://www.tradingview.com/script/PbJeJTH4-The-Stocashi-Stochastic-RSI-Heikin-Ashi/

Formula:
    Center smoothed stochastic RSI at zero, average K and D for the close and lag it for the
    open. Use available RSI extrema and require valid smoothing windows.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Previous synthetic close. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - window (int): Secondary trailing window. Default is 14.
    - smooth (int): Smoothing period. Default is 8.
    - signal (int): Signal smoothing period. Default is 3.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns stca_open, stca_high, stca_low, stca_close. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    stca_open:
        Previous synthetic close.
    stca_high:
        Maximum of K and both body endpoints.
    stca_low:
        Minimum of K and both body endpoints.
    stca_close:
        Average of K and D.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['stca_open', 'stca_high', 'stca_low', 'stca_close']] = bta.stocashi(df['close'])

    # Method 2: Inspect one output
    result = bta.stocashi(df['close'])
    feature = result['stca_open']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.stocashi(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stocashi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stocashi)


if __name__ == "__main__":
    test()
