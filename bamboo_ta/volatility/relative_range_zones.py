"""Closed-bar Relative Range Zones calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def relative_range_zones(
    high: pd.Series,
    low: pd.Series,
    length: int = 60,
    smooth: int = 5,
    upper: float = 1.5,
    middle: float = 1.25,
    lower: float = 0.75,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Relative Range Zones."""
    positive(length=length, smooth=smooth)
    bounded(upper, 0)
    bounded(middle, 0)
    bounded(lower, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Compare smoothed high-relative range in percent against three multiples of the long
    # average.
    range_percent = 100 * ratio(high - low, high)
    long_mean = mean(range_percent, length)
    values = (mean(range_percent, smooth), long_mean * upper, long_mean * middle, long_mean * lower)
    result = pd.DataFrame(
        dict(zip(["rrz_fast", "rrz_upper", "rrz_middle", "rrz_lower"], values, strict=True)),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


relative_range_zones.__doc__ = """
Name:
    Relative Range Zones

Description:
    Compare smoothed high-relative range in percent against three multiples of the long
    average.
    First non-missing values on the default reference path (one-based): rrz_fast=5, rrz_upper=60, rrz_middle=60, rrz_lower=60.

Sources:
    LinearRegressionLunatic, Pine Script v5, archive 122818, revision 220863 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/kPgRtIZp_Volatilidade%20%25.pine

Formula:
    Compare smoothed high-relative range in percent against three multiples of the long average.

Availability:
    Leading missing rows on the default reference input: 4
    (rrz_fast); 59 (rrz_upper, rrz_middle, rrz_lower). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Fast is the short average of percentage range. Compare it with the upper, middle and lower
    multiples of the long mean. Large values measure volatility in either direction.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 60.
    - smooth (int): Smooth in bars. Default is 5.
    - upper (float): Upper. Default is 1.5.
    - middle (float): Middle. Default is 1.25.
    - lower (float): Lower. Default is 0.75.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrz_fast, rrz_upper, rrz_middle, rrz_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rrz_fast:
        Calculation in local variables: mean(range_percent, smooth)
    rrz_upper:
        Calculation in local variables: long_mean * upper
    rrz_middle:
        Calculation in local variables: long_mean * middle
    rrz_lower:
        Calculation in local variables: long_mean * lower

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrz_fast', 'rrz_upper', 'rrz_middle', 'rrz_lower']] = bta.relative_range_zones(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.relative_range_zones(length=62, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.relative_range_zones(df['high'], df['low'])
    feature = result['rrz_fast']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_range_zones", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(relative_range_zones)


if __name__ == "__main__":
    test()
