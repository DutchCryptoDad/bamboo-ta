"""Closed-bar calculation for archive study 4599."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def extreme_volumes(
    volume: pd.Series,
    length: int = 200,
    threshold: float = 5.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate extreme volumes."""
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)

    # Count bars whose volume multiple reaches the threshold.
    extreme_ratio = ratio(volume, mean(volume, length))
    extreme_event = extreme_ratio >= threshold
    extreme_count = extreme_event.cumsum()
    result = pd.DataFrame(
        {
            "extreme_ratio": extreme_ratio,
            "extreme_event": extreme_event.astype(int),
            "extreme_count": extreme_count.astype(int),
        },
        index=volume.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


extreme_volumes.__doc__ = """
Name:
    Extreme Volumes

Description:
    Closed-bar outputs for Extreme Volumes.
    First finite candle on the reference path (one-based):
    extreme_ratio=200.
    Event or state columns: extreme_event, extreme_count.

Sources:
    LucasVivien, Pine Script v4, archive 4599, revision 4613.
    https://www.tradingview.com/script/QfvTPagG-Extreme-Volumes/

Formula:
    Count bars whose volume multiple reaches the threshold.

Availability:
    Leading missing rows on the default reference input: 199
    (extreme_ratio); 0 (extreme_event, extreme_count). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read extreme_ratio alongside extreme_event on the same row. The individual fields are
    described below.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 200.
    - threshold (float): Trigger level. Default is 5.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns extreme_ratio, extreme_event, extreme_count.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    extreme_ratio:
        Calculation in local variables: ratio(volume, mean(volume, length))
    extreme_event:
        One when extreme_ratio >= threshold, otherwise zero.
    extreme_count:
        One when extreme_event.cumsum(), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['extreme_ratio', 'extreme_event', 'extreme_count']
    df[columns] = bta.extreme_volumes(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.extreme_volumes(length=202, threshold=2.0, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.extreme_volumes(df['volume'])
    feature = result['extreme_ratio']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("extreme_volumes", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(extreme_volumes)


if __name__ == "__main__":
    test()
