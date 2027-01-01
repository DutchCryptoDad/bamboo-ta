"""Closed-candle Volume Exhaustion calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_exhaustion(
    volume: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the positive part of the normalized difference between one and two Hull volume smoothings."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)
    base = hull(volume, length)
    gap = base - hull(base, length)
    width = ema(highest(gap, length) - lowest(gap, length), length)
    raw = 100 * ratio(gap, width)
    value = choose(raw > 0, raw, 0)
    result = pd.DataFrame({"vex_value": value}, index=volume.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_exhaustion.__doc__ = """
Name:
    Volume Exhaustion

Description:
    Measure the positive part of the normalized difference between one and two Hull volume
    smoothings.

Sources:
    Volume Exhaustion [AlgoAlpha] by AlgoAlpha, Pine v5, revision 232047 (MPL-2.0).
    https://www.tradingview.com/script/u5QQ6rZT/

Formula:
    base = hull(volume, length)
    gap = base - hull(base, length)
    width = ema(highest(gap, length) - lowest(gap, length), length)
    raw = 100 * ratio(gap, width)
    value = choose(raw > 0, raw, 0)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vex_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Measure the positive part of the normalized difference between one and two Hull volume
    smoothings. Read the current row before applying any shift or fill.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vex_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vex_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vex_value']] = bta.volume_exhaustion(df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_exhaustion(length=36, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_exhaustion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_exhaustion)


if __name__ == "__main__":
    test()
