"""Closed-bar theil sen slope."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def theil_sen_slope(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Median of all pairwise slopes."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.robust_trend(a, "theil"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "theil_sen_slope", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


theil_sen_slope.__doc__ = """
Name:
    Theil-Sen Slope

Description:
    Median of all pairwise slopes.

Sources:
    Theil-Sen median pairwise slope estimator.

Formula:
    Median of (close[j] - close[i]) / (j - i) over all i < j.

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Robust price change per bar, positive for rising trends.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: theil_sen_slope on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    theil_sen_slope:
        Robust price change per bar, positive for rising trends.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.theil_sen_slope(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.theil_sen_slope(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("theil_sen_slope", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(theil_sen_slope)


if __name__ == "__main__":
    test()
