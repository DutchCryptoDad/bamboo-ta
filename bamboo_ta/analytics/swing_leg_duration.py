"""Closed-bar swing leg duration."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def swing_leg_duration(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Confirm legs on closes breaking the previous range. Start each subsequent leg from the last extreme. Bars since confirmation inclusive."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.swings(close, length, "duration")
    offset = get_offset(offset)
    result = core.output(result, close.index, "swing_leg_duration", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


swing_leg_duration.__doc__ = """
Name:
    Swing Leg Duration

Description:
    Confirm legs on closes breaking the previous range. Start each subsequent leg from the
    last extreme. Bars since confirmation inclusive.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = swings(close, length, 'duration')

Availability:
    First breakout after ten bars by default. Ratios require nonzero prior amplitude. Read at
    the current close. Undefined ratios remain missing before optional filling.

Interpretation:
    Bars since confirmation inclusive.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 10.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: swing_leg_duration on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    swing_leg_duration:
        Bars since confirmation inclusive.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.swing_leg_duration(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.swing_leg_duration(length=12, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_leg_duration", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(swing_leg_duration)


if __name__ == "__main__":
    test()
