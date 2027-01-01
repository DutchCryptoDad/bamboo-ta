"""Closed-bar session volume curve."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def session_volume_curve(
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Cumulative volume today divided by the mean total of prior sessions."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (volume,)):
        return None
    if not core.validate(volume):
        return None
    volume = core.clean(volume)
    day = core.calendar(volume)
    totals = volume.groupby(day).sum(min_count=1).shift().rolling(length).mean()
    result = core.ratio(
        volume.groupby(day).cumsum(), pd.Series(totals.reindex(day).to_numpy(), index=volume.index)
    )
    offset = get_offset(offset)
    result = core.output(result, volume.index, "session_volume_curve", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


session_volume_curve.__doc__ = """
Name:
    Session Volume Curve

Description:
    Cumulative volume today divided by the mean total of prior sessions.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    day = calendar(volume)
    totals = volume.groupby(day).sum(min_count=1).shift().rolling(length).mean()
    result = ratio(volume.groupby(day).cumsum(), pd.Series(totals.reindex(day).to_numpy(), index=volume.index))

Availability:
    After 20 complete observed days by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    One means a typical full day’s volume has already traded.

Parameters:
    - volume (pd.Series): Traded quantity.
    - length (int): Prior observed sessions. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: session_volume_curve on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    session_volume_curve:
        One means a typical full day’s volume has already traded.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.session_volume_curve(df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.session_volume_curve(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("session_volume_curve", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(session_volume_curve)


if __name__ == "__main__":
    test()
