"""Tma residual bands on closed candles."""

import pandas as pd
from numpy import sqrt

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def tma_residual_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 22,
    multiplier: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Center bands on doubly averaged typical price and exponentially smooth squared residuals with weight one divided by twice length plus one."""
    positive(length=length)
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
    price = (high + low + close) / 3
    center = mean(mean(price, length), length)
    diff = price - center
    width = multiplier * sqrt(ema(diff * diff, 4 * length + 1))
    upper = center + width
    lower = center - width
    table = pd.DataFrame(
        {
            "tma_residual_bands_center": center,
            "tma_residual_bands_upper": upper,
            "tma_residual_bands_lower": lower,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


tma_residual_bands.__doc__ = """
Name:
    Tma Residual Bands

Description:
    Center bands on doubly averaged typical price and exponentially smooth squared
    residuals with weight one divided by twice length plus one.

Sources:
    TMA Volatility Bands by achirameegasthanne, Pine v6, revision 198249 (MPL-2.0).
    https://www.tradingview.com/script/QgEGRBtz/

Formula:
    price = (high + low + close) / 3
    center = mean(mean(price, length), length)
    diff = price - center
    width = multiplier * sqrt(ema(diff * diff, 4 * length + 1))
    upper = center + width
    lower = center - width

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    center=42, upper=42, lower=42.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Center bands on doubly averaged typical price and exponentially smooth squared
    residuals with weight one divided by twice length plus one.
    The first squared residual seeds the variance before recursive smoothing.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 22.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tma_residual_bands_center, tma_residual_bands_upper, tma_residual_bands_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    tma_residual_bands_center:
        Current value of mean(mean(price, length), length).
    tma_residual_bands_upper:
        Current value of center + width.
    tma_residual_bands_lower:
        Current value of center - width.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tma_residual_bands_center', 'tma_residual_bands_upper', 'tma_residual_bands_lower']] = bta.tma_residual_bands(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.tma_residual_bands(length=23, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("tma_residual_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(tma_residual_bands)


if __name__ == "__main__":
    test()
