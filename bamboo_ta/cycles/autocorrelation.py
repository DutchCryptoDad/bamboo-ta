"""Autocorrelation for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def autocorrelation(
    close: pd.Series,
    length: int = 250,
    lag: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Test whether price levels repeat at a specified delay. Repeat with different lags to build the source spectrum."""
    positive(length=length, lag=lag)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Calculate Pearson correlation of the latest length pairs with the series delayed by lag bars.
    positive(length=length - 1)

    def centered(block: np.ndarray) -> np.ndarray:
        return block - block.mean(axis=1, keepdims=True)

    corr = np.full(len(close), np.nan)
    if length + lag <= len(close):
        blocks = np.lib.stride_tricks.sliding_window_view(close.to_numpy(), length)
        for start in range(0, len(blocks) - lag, 512):
            end = min(start + 512, len(blocks) - lag)
            past = centered(blocks[start:end])
            current = centered(blocks[start + lag : end + lag])
            scale = np.sqrt(np.vecdot(current, current) * np.vecdot(past, past))
            corr[start + lag + length - 1 : end + lag + length - 1] = np.divide(
                np.vecdot(current, past), scale, out=np.full(end - start, np.nan), where=scale > 0
            )
    values = (pd.Series(corr, index=close.index),)
    result = pd.DataFrame(dict(zip(["acf_value"], values, strict=True)), index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


autocorrelation.__doc__ = """
Name:
    Autocorrelation

Description:
    Test whether price levels repeat at a specified delay. Repeat with different lags to build
    the source spectrum.

Sources:
    autocorrelation_plot by yatrader2, Pine v4, revision 223919 (MPL-2.0).
    https://www.tradingview.com/script/n0uOv586-Autocorrelation-Plot/

Formula:
    Calculate Pearson correlation of the latest length pairs with the series delayed by lag
    bars. First available at length plus lag. Constant windows are undefined.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Correlation from -1 to 1 for the chosen lag. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 250.
    - lag (int): Delay in bars. Default is 1.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns acf_value. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    acf_value:
        Correlation from -1 to 1 for the chosen lag.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['acf_value']] = bta.autocorrelation(df['close'])

    # Method 2: Inspect one output
    result = bta.autocorrelation(df['close'])
    feature = result['acf_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.autocorrelation(length=64, lag=5, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("autocorrelation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(autocorrelation)


if __name__ == "__main__":
    test()
