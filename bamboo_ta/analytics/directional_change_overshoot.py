"""Closed-bar directional change overshoot."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def directional_change_overshoot(
    close: pd.Series,
    threshold: float = 0.03,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fractional extension in the prevailing direction since its confirmation price."""
    core.number(threshold, "threshold", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.change(close, threshold, "depth")
    offset = get_offset(offset)
    result = core.output(result, close.index, "directional_change_overshoot", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


directional_change_overshoot.__doc__ = """
Name:
    Directional Change Overshoot

Description:
    Fractional extension in the prevailing direction since its confirmation price.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = change(close, threshold, 'depth')

Availability:
    Available after a threshold reversal. Gaps reset the detector. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Positive for extension up from an upward confirmation, negative for extension down.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - threshold (float): Fractional reversal level between zero and one. Default is 0.03.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: directional_change_overshoot on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    directional_change_overshoot:
        Positive for extension up from an upward confirmation, negative for extension down.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.directional_change_overshoot(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.directional_change_overshoot(threshold=0.027, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_change_overshoot", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(directional_change_overshoot)


if __name__ == "__main__":
    test()
