"""Closed-bar session gap fill."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def session_gap_fill(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Maximum penetration toward the prior close as a fraction of the opening gap, clipped to one."""
    if any(
        verify_series(value, 1) is None
        for value in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    if not core.validate(open_, high, low, close):
        return None
    open_ = core.clean(open_)
    high = core.clean(high)
    low = core.clean(low)
    close = core.clean(close)
    start = core.opening(open_)
    gap = start - core.previous(close, "last")
    day = core.calendar(close)
    extreme = low.groupby(day).cummin().where(gap > 0, high.groupby(day).cummax())
    result = core.ratio(start - extreme, gap).clip(0, 1)
    offset = get_offset(offset)
    result = core.output(result, open_.index, "session_gap_fill", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


session_gap_fill.__doc__ = """
Name:
    Session Gap Fill

Description:
    Maximum penetration toward the prior close as a fraction of the opening gap, clipped to
    one.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    start = opening(open_)
    gap = start - previous(close, 'last')
    day = calendar(close)
    extreme = low.groupby(day).cummin().where(gap > 0, high.groupby(day).cummax())
    result = ratio(start - extreme, gap).clip(0, 1)

Availability:
    First bar of the second observed day. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    One denotes a filled gap. A zero opening gap is undefined.

Parameters:
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: session_gap_fill on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    session_gap_fill:
        One denotes a filled gap. A zero opening gap is undefined.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.session_gap_fill(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.session_gap_fill(offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("session_gap_fill", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(session_gap_fill)


if __name__ == "__main__":
    test()
