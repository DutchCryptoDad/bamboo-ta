"""Closed-bar session return."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def session_return(
    open_: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Return since the first observed opening price of each calendar day."""
    if any(
        verify_series(value, 1) is None
        for value in (
            open_,
            close,
        )
    ):
        return None
    if not core.validate(open_, close):
        return None
    open_ = core.clean(open_)
    close = core.clean(close)
    result = core.ratio(close, core.opening(open_)) - 1
    offset = get_offset(offset)
    result = core.output(result, open_.index, "session_return", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


session_return.__doc__ = """
Name:
    Session Return

Description:
    Return since the first observed opening price of each calendar day.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    result = ratio(close, opening(open_)) - 1

Availability:
    First row of each day. Read at the current close. Undefined ratios remain missing before
    optional filling.

Interpretation:
    Positive for closes above the session open.

Parameters:
    - open_ (pd.Series): Opening prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: session_return on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    session_return:
        Positive for closes above the session open.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.session_return(df['open'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.session_return(offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("session_return", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(session_return)


if __name__ == "__main__":
    test()
