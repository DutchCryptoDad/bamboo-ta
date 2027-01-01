"""Closed-bar level retest latency."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def level_retest_latency(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Use closes above the previous trailing high as breakouts. Bars from the most recent breakout to a downward retest of its level, reported on contact."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.breakout(close, length, "retest")
    offset = get_offset(offset)
    result = core.output(result, close.index, "level_retest_latency", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


level_retest_latency.__doc__ = """
Name:
    Level Retest Latency

Description:
    Use closes above the previous trailing high as breakouts. Bars from the most recent
    breakout to a downward retest of its level, reported on contact.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = breakout(close, length, 'retest')

Availability:
    Breakouts begin after 20 bars by default. Resolve one bar later, with another 19 bars for
    the rate. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    Bars from the most recent breakout to a downward retest of its level, reported on contact.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: level_retest_latency on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    level_retest_latency:
        Bars from the most recent breakout to a downward retest of its level, reported on contact.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.level_retest_latency(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.level_retest_latency(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("level_retest_latency", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(level_retest_latency)


if __name__ == "__main__":
    test()
