"""Closed-bar overnight return."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def overnight_return(
    open_: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Change from the preceding day’s last valid close to today’s first opening price."""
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
    result = core.ratio(core.opening(open_), core.previous(close, "last")) - 1
    offset = get_offset(offset)
    result = core.output(result, open_.index, "overnight_return", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


overnight_return.__doc__ = """
Name:
    Overnight Return

Description:
    Change from the preceding day’s last valid close to today’s first opening price.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    result = ratio(opening(open_), previous(close, 'last')) - 1

Availability:
    First bar of the second observed day. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    Constant during the day, positive for a gap up.

Parameters:
    - open_ (pd.Series): Opening prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: overnight_return on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    overnight_return:
        Constant during the day, positive for a gap up.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.overnight_return(df['open'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.overnight_return(offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("overnight_return", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(overnight_return)


if __name__ == "__main__":
    test()
