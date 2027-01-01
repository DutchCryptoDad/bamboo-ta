"""Taylor high volume filter on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def taylor_high_volume_filter(
    volume: pd.Series,
    length: int = 21,
    threshold: float = 144.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Retain volume at or above the configured percentage of its Wilder mean and suppress lower observations. Preserve raw volume during warm-up as in the source."""
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(s, 1) is None for s in (volume,)):
        return None
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    average = seeded_rma(volume, length)
    relative = 100 * ratio(volume, average)
    filtered = choose(relative < threshold, 0, volume)
    table = pd.DataFrame(
        {
            "taylor_high_volume_filter_average": average,
            "taylor_high_volume_filter_relative": relative,
            "taylor_high_volume_filter_filtered": filtered,
        },
        index=volume.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


taylor_high_volume_filter.__doc__ = """
Name:
    Taylor High Volume Filter

Description:
    Retain volume at or above the configured percentage of its Wilder mean and suppress
    lower observations. Preserve raw volume during warm-up as in the source.

Sources:
    High Volume Filter - Taylor V1 by TaylorT-DragonX, Pine v4, revision 175331 (MPL-2.0).
    https://www.tradingview.com/script/6nyTAVXA/

Formula:
    average = seeded_rma(volume, length)
    relative = 100 * ratio(volume, average)
    filtered = choose(relative < threshold, 0, volume)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    average=20, relative=20, filtered=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Retain volume at or above the configured percentage of its Wilder mean and suppress
    lower observations. Preserve raw volume during warm-up as in the source.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 21.
    - threshold (float): Nonnegative threshold. Default is 144.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns taylor_high_volume_filter_average, taylor_high_volume_filter_relative, taylor_high_volume_filter_filtered.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    taylor_high_volume_filter_average:
        Current value of seeded_rma(volume, length).
    taylor_high_volume_filter_relative:
        Current value of 100 * ratio(volume, average).
    taylor_high_volume_filter_filtered:
        Current value of choose(relative < threshold, 0, volume).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['taylor_high_volume_filter_average', 'taylor_high_volume_filter_relative', 'taylor_high_volume_filter_filtered']] = bta.taylor_high_volume_filter(df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.taylor_high_volume_filter(length=22, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("taylor_high_volume_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(taylor_high_volume_filter)


if __name__ == "__main__":
    test()
