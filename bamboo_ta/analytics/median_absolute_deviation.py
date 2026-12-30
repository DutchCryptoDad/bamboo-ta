"""Closed-bar median absolute deviation."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def median_absolute_deviation(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Median of absolute deviations from the window median."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.mad)
    offset = get_offset(offset)
    result = core.output(result, close.index, "median_absolute_deviation", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


median_absolute_deviation.__doc__ = """
Name:
    Median Absolute Deviation

Description:
    Median of absolute deviations from the window median.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    result = windows(close, length, mad)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    The unscaled MAD is in input units.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: median_absolute_deviation on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    median_absolute_deviation:
        The unscaled MAD is in input units.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.median_absolute_deviation(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.median_absolute_deviation(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("median_absolute_deviation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(median_absolute_deviation)


if __name__ == "__main__":
    test()
