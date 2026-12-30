"""Closed-bar lomb scargle period."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def lomb_scargle_period(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Period in days at the strongest Lomb-Scargle peak of demeaned closes on 2n linearly spaced frequencies from one cycle per nominal window to half the mean sample rate."""
    length = core.count(length, 5)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.lomb(close, length)
    offset = get_offset(offset)
    result = core.output(result, close.index, "lomb_scargle_period", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


lomb_scargle_period.__doc__ = """
Name:
    Lomb-Scargle Period

Description:
    Period in days at the strongest Lomb-Scargle peak of demeaned closes on 2n linearly spaced
    frequencies from one cycle per nominal window to half the mean sample rate.

Sources:
    Classical Lomb-Scargle periodogram of demeaned observations.

Formula:
    result = lomb(close, length)

Availability:
    Requires 32 rows by default and three distinct times. Read at the current close. Undefined
    ratios remain missing before optional filling.

Interpretation:
    Use for time-ordered irregular observations with a DatetimeIndex.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 5. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: lomb_scargle_period on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    lomb_scargle_period:
        Use for time-ordered irregular observations with a DatetimeIndex.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.lomb_scargle_period(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.lomb_scargle_period(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("lomb_scargle_period", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(lomb_scargle_period)


if __name__ == "__main__":
    test()
