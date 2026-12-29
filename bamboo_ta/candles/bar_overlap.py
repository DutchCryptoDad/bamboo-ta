"""Closed-bar calculation for archive study 4377."""
import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bar_overlap(
    high: pd.Series,
    low: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate bar overlap."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (high, low,)):
        return None
    high = high.astype(float)
    low = low.astype(float)

    shared = np.minimum(high, high.shift()) - np.maximum(low, low.shift())
    overlap_fraction = ratio(shared.clip(lower=0), high - low)
    overlap_average = mean(overlap_fraction, length)
    result = pd.DataFrame({
        "overlap_fraction": overlap_fraction,
        "overlap_average": overlap_average,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bar_overlap.__doc__ = """
Name:
    Bar Overlap

Description:
    Closed-bar outputs for Bar Overlap - Sort of inside bars.
    First finite candle on the reference path (one-based):
    overlap_fraction=2, overlap_average=11.

Sources:
    callmejaytrader, Pine Script v5, archive 4377, revision 4391.
    https://www.tradingview.com/script/hqs9zZE3-Bar-Overlap-Sort-of-inside-bars/

Formula:
    Intersection with previous range divided by current span and its mean.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns overlap_fraction, overlap_average.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['overlap_fraction', 'overlap_average']
    df[columns] = bta.bar_overlap(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bar_overlap(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bar_overlap)


if __name__ == "__main__":
    test()
