"""Closed-bar rolling mode."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_mode(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Most frequent exact value. Ties resolve to the smallest observation."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = close.rolling(length).apply(core.mode, raw=True)
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_mode", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_mode.__doc__ = """
Name:
    Rolling Mode

Description:
    Most frequent exact value. Ties resolve to the smallest observation.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    result = close.rolling(length).apply(mode, raw=True)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Useful for discrete tick prices. Unique observations return the minimum.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_mode on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_mode:
        Useful for discrete tick prices. Unique observations return the minimum.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.rolling_mode(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_mode(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_mode", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_mode)


if __name__ == "__main__":
    test()
