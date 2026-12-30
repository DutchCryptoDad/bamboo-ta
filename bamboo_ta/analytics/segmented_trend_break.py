"""Closed-bar segmented trend break."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def segmented_trend_break(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Difference of OLS slopes on the second and first halves, with the extra odd bar in the second half."""
    length = core.count(length, 6)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        close, length, lambda a: core.slope(a[:, length // 2 :]) - core.slope(a[:, : length // 2])
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "segmented_trend_break", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


segmented_trend_break.__doc__ = """
Name:
    Segmented Trend Break

Description:
    Difference of OLS slopes on the second and first halves, with the extra odd bar in the
    second half.

Sources:
    Least squares, rank statistics and robust regression on evenly spaced bars.

Formula:
    result = windows(close, length, lambda a: slope(a[:, length // 2:]) - slope(a[:, :length // 2]))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    A positive shift indicates a steeper later slope.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 6. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: segmented_trend_break on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    segmented_trend_break:
        A positive shift indicates a steeper later slope.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.segmented_trend_break(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.segmented_trend_break(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("segmented_trend_break", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(segmented_trend_break)


if __name__ == "__main__":
    test()
