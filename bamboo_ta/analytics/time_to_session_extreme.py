"""Closed-bar time to session extreme."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def time_to_session_extreme(
    high: pd.Series, offset: int = 0, fillna: bool | float | str | None = None, prefix: str = ""
) -> pd.Series | None:
    """Zero-based session bar number of the latest running high."""
    if any(verify_series(value, 1) is None for value in (high,)):
        return None
    if not core.validate(high):
        return None
    high = core.clean(high)
    result = core.extreme_time(high)
    offset = get_offset(offset)
    result = core.output(result, high.index, "time_to_session_extreme", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


time_to_session_extreme.__doc__ = """
Name:
    Time To Session Extreme

Description:
    Zero-based session bar number of the latest running high.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    result = extreme_time(high)

Availability:
    From first valid high each day. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    A rising index marks repeated tests or new highs.

Parameters:
    - high (pd.Series): High prices.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: time_to_session_extreme on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    time_to_session_extreme:
        A rising index marks repeated tests or new highs.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.time_to_session_extreme(df['high'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.time_to_session_extreme(offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("time_to_session_extreme", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(time_to_session_extreme)


if __name__ == "__main__":
    test()
