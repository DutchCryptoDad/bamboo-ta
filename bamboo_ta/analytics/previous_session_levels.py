"""Closed-bar previous session levels."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def previous_session_levels(
    high: pd.Series,
    low: pd.Series,
    fraction: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Project a fractional level inside the preceding observed calendar day’s high-low range."""
    core.number(fraction, "fraction", True)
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
    upper = core.previous(high, "max")
    lower = core.previous(low, "min")
    result = lower + fraction * (upper - lower)
    offset = get_offset(offset)
    result = core.output(result, high.index, "previous_session_levels", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


previous_session_levels.__doc__ = """
Name:
    Previous Session Levels

Description:
    Project a fractional level inside the preceding observed calendar day’s high-low range.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    upper = previous(high, 'max')
    lower = previous(low, 'min')
    result = lower + fraction * (upper - lower)

Availability:
    First bar of the second observed day. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    The default gives the midpoint between prior extremes.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - fraction (float): Location strictly between prior low and high. Default is 0.5.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: previous_session_levels on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    previous_session_levels:
        The default gives the midpoint between prior extremes.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.previous_session_levels(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.previous_session_levels(fraction=0.45, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("previous_session_levels", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(previous_session_levels)


if __name__ == "__main__":
    test()
