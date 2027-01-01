"""Normalized Volume Pressure for closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def normalized_volume_pressure(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 80,
    smooth: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Contrast normalized high-side and low-side candle pressure."""
    positive(length=length, smooth=smooth)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Divide each close-to-extreme distance and volume by their own EMAs.
    relative = ratio(volume, ema(volume, length))
    buy = ema(relative * ratio(close - low, ema(close - low, length)), smooth)
    sell = ema(relative * ratio(high - close, ema(high - close, length)), smooth)
    values = buy, sell, buy - sell
    result = pd.DataFrame(
        dict(zip(["nvp_buy", "nvp_sell", "nvp_net"], values, strict=True)), index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


normalized_volume_pressure.__doc__ = """
Name:
    Normalized Volume Pressure

Description:
    Contrast normalized high-side and low-side candle pressure.

Sources:
    Buying and Selling Smoothed with Histogram by ceyhun, Pine v4, revision 232970 (MPL-2.0).
    https://www.tradingview.com/script/uuKIcnY6/

Formula:
    Divide each close-to-extreme distance and volume by their own EMAs. EMA-smooth each
    distance ratio times relative volume. First nonzero denominators seed the lines.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Normalized buying force. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Primary observation window or period. Default is 80.
    - smooth (int): Smoothing period. Default is 20.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns nvp_buy, nvp_sell, nvp_net. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    nvp_buy:
        Normalized buying force.
    nvp_sell:
        Normalized selling force.
    nvp_net:
        Buy minus sell.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['nvp_buy', 'nvp_sell', 'nvp_net']] = bta.normalized_volume_pressure(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.normalized_volume_pressure(df['high'], df['low'], df['close'], df['volume'])
    feature = result['nvp_buy']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.normalized_volume_pressure(length=82, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("normalized_volume_pressure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(normalized_volume_pressure)


if __name__ == "__main__":
    test()
