"""Closed-bar opening range."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def opening_range(
    high: pd.Series,
    low: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Width of the high-low range formed by the first length bars of each calendar day."""
    length = core.count(length, 1)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
        )
    ):
        return None
    if not core.validate(high, low):
        return None
    high = core.clean(high)
    low = core.clean(low)
    result = core.opening_range(high, low, length)
    offset = get_offset(offset)
    result = core.output(result, high.index, "opening_range", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


opening_range.__doc__ = """
Name:
    Opening Range

Description:
    Width of the high-low range formed by the first length bars of each calendar day.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    result = opening_range(high, low, length)

Availability:
    Available at the requested bar count of each day, one by default. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Compare later movement with this fixed opening width.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - length (int): Opening bars per session. Minimum 1. Default is 1.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: opening_range on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    opening_range:
        Compare later movement with this fixed opening width.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.opening_range(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.opening_range(length=3, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("opening_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(opening_range)


if __name__ == "__main__":
    test()
