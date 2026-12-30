"""Closed-bar swing retracement depth."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def swing_retracement_depth(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Confirm legs on closes breaking the previous range. Start each subsequent leg from the last extreme. Absolute pullback from the leg extreme divided by current leg amplitude."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.swings(close, length, "depth")
    offset = get_offset(offset)
    result = core.output(result, close.index, "swing_retracement_depth", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


swing_retracement_depth.__doc__ = """
Name:
    Swing Retracement Depth

Description:
    Confirm legs on closes breaking the previous range. Start each subsequent leg from the
    last extreme. Absolute pullback from the leg extreme divided by current leg amplitude.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = swings(close, length, 'depth')

Availability:
    First breakout after ten bars by default. Ratios require nonzero prior amplitude. Read at
    the current close. Undefined ratios remain missing before optional filling.

Interpretation:
    Absolute pullback from the leg extreme divided by current leg amplitude.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 10.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: swing_retracement_depth on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    swing_retracement_depth:
        Absolute pullback from the leg extreme divided by current leg amplitude.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.swing_retracement_depth(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.swing_retracement_depth(length=12, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_retracement_depth", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(swing_retracement_depth)


if __name__ == "__main__":
    test()
