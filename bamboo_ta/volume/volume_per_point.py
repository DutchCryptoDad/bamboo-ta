"""Closed-candle Volume Per Point calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_per_point(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure volume per price unit and its trailing average. A zero range is undefined."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    volume = volume.astype(float)
    value = ratio(volume, high - low)
    average = mean(value, length)
    result = pd.DataFrame({"vpp_value": value, "vpp_average": average}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_per_point.__doc__ = """
Name:
    Volume Per Point

Description:
    Measure volume per price unit and its trailing average. A zero range is undefined.

Sources:
    Volume per Point by JulyVibes, Pine v4, revision 168622 (MPL-2.0).
    https://www.tradingview.com/script/10XmHfge/

Formula:
    value = ratio(volume, high - low)
    average = mean(value, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vpp_value=0, vpp_average=14.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure volume per price unit and its trailing average. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 15.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vpp_value, vpp_average.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vpp_value:
        Value of value on the current candle.
    vpp_average:
        Value of average on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vpp_value', 'vpp_average']] = bta.volume_per_point(df['high'], df['low'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_per_point(length=17, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_per_point", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_per_point)


if __name__ == "__main__":
    test()
