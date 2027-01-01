"""Closed-candle ADX Volatility Waves calculations."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adx_volatility_waves(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    smooth: int = 50,
    period: int = 14,
    width: float = 1.5,
    factor: float = 0.8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Expand volatility bands when directional strength increases."""
    positive(length=length)
    positive(smooth=smooth)
    positive(period=period)
    bounded(width, 0)
    bounded(factor, 0)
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
    a = high.diff()
    b = -low.diff()
    p = seeded_rma(a.where((a > b) & (a > 0), 0.0).where(a.notna()), period)
    m = seeded_rma(b.where((b > a) & (b > 0), 0.0).where(b.notna()), period)
    adx = seeded_rma(ratio(100 * (p - m).abs(), p + m).mask((p + m) == 0, 0.0), period)
    dev = deviation(close, length) * width * (1 + factor * adx / 100)
    center = mean(close, length)
    top = mean(center + dev, smooth)
    floor = mean(center - dev, smooth)
    values = adx, top, floor, top - floor
    result = pd.DataFrame(
        dict(zip(["avw_adx", "avw_upper", "avw_lower", "avw_span"], values, strict=True)),
        index=high.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adx_volatility_waves.__doc__ = """
Name:
    ADX Volatility Waves

Description:
    Expand volatility bands when directional strength increases.

Sources:
    ADX Volatility Waves [BOSWaves] by BOSWaves, Pine v6, revision 171011 (MPL-2.0).
    https://www.tradingview.com/script/31FxM7aE-ADX-Volatility-Waves-BOSWaves/

Formula:
    Use equal Wilder DI and ADX periods from the first price change. Scale population
    deviation by width times one plus factor times ADX divided by 100. Smooth each edge over
    smooth complete observations and measure the zone width before decorative subdivisions.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Trend strength. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 20.
    - smooth (int): Smoothing window. Default is 50.
    - period (int): Secondary window in bars. Default is 14.
    - width (float): Non-negative distance multiplier. Default is 1.5.
    - factor (float): Non-negative scale factor. Default is 0.8.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns avw_adx, avw_upper, avw_lower, avw_span. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    avw_adx:
        Trend strength.
    avw_upper:
        Smoothed upper boundary.
    avw_lower:
        Smoothed lower boundary.
    avw_span:
        Distance between boundaries.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['avw_adx', 'avw_upper', 'avw_lower', 'avw_span']] = bta.adx_volatility_waves(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.adx_volatility_waves(df['high'], df['low'], df['close'])
    feature = result['avw_adx']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.adx_volatility_waves(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adx_volatility_waves", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adx_volatility_waves)


if __name__ == "__main__":
    test()
