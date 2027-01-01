"""Closed-bar session close location."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def session_close_location(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Locate the current close within today’s range so far."""
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
            close,
        )
    ):
        return None
    if not core.validate(high, low, close):
        return None
    high = core.clean(high)
    low = core.clean(low)
    close = core.clean(close)
    day = core.calendar(close)
    lo = low.groupby(day).cummin()
    result = core.ratio(close - lo, high.groupby(day).cummax() - lo)
    offset = get_offset(offset)
    result = core.output(result, high.index, "session_close_location", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


session_close_location.__doc__ = """
Name:
    Session Close Location

Description:
    Locate the current close within today’s range so far.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    day = calendar(close)
    lo = low.groupby(day).cummin()
    result = ratio(close - lo, high.groupby(day).cummax() - lo)

Availability:
    Available when the day’s range first becomes nonzero. Read at the current close. Undefined
    ratios remain missing before optional filling.

Interpretation:
    One indicates a running session high.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: session_close_location on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    session_close_location:
        One indicates a running session high.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.session_close_location(df['high'], df['low'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.session_close_location(offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("session_close_location", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(session_close_location)


if __name__ == "__main__":
    test()
