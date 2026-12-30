"""Closed-bar trailing savitzky golay."""

import pandas as pd
from scipy import signal

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def trailing_savitzky_golay(
    close: pd.Series,
    length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Endpoint of a trailing quadratic least-squares fit."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    weights = signal.savgol_coeffs(length, 2, pos=length - 1, use="dot")
    result = core.windows(close, length, lambda a: a @ weights)
    offset = get_offset(offset)
    result = core.output(result, close.index, "trailing_savitzky_golay", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


trailing_savitzky_golay.__doc__ = """
Name:
    Trailing Savitzky-Golay Filter

Description:
    Endpoint of a trailing quadratic least-squares fit.

Sources:
    Savitzky-Golay local polynomial filter evaluated at the trailing endpoint.

Formula:
    weights = signal.savgol_coeffs(length, 2, pos=length - 1, use='dot')
    result = windows(close, length, lambda a: a @ weights)

Availability:
    The first complete window ends at bar 15 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Smooth the latest close without centered lookahead.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Smoothing span or filter period in bars. Minimum 3. Default is 15.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: trailing_savitzky_golay on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    trailing_savitzky_golay:
        Smooth the latest close without centered lookahead.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.trailing_savitzky_golay(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.trailing_savitzky_golay(length=17, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trailing_savitzky_golay", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trailing_savitzky_golay)


if __name__ == "__main__":
    test()
