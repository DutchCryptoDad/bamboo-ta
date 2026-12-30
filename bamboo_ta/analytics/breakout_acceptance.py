"""Closed-bar breakout acceptance."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def breakout_acceptance(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Use closes above the previous trailing high as breakouts. One on the next bar if still above the broken level, otherwise zero."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.breakout(close, length, "acceptance")
    offset = get_offset(offset)
    result = core.output(result, close.index, "breakout_acceptance", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


breakout_acceptance.__doc__ = """
Name:
    Breakout Acceptance

Description:
    Use closes above the previous trailing high as breakouts. One on the next bar if still
    above the broken level, otherwise zero.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = breakout(close, length, 'acceptance')

Availability:
    Breakouts begin after 20 bars by default. Resolve one bar later, with another 19 bars for
    the rate. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    One on the next bar if still above the broken level, otherwise zero.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: breakout_acceptance on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    breakout_acceptance:
        One on the next bar if still above the broken level, otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.breakout_acceptance(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.breakout_acceptance(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breakout_acceptance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breakout_acceptance)


if __name__ == "__main__":
    test()
