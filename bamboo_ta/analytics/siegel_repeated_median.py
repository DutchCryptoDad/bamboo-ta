"""Closed-bar siegel repeated median."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def siegel_repeated_median(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Median across bars of each bar’s median slope to all other bars."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.robust_trend(a, "siegel"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "siegel_repeated_median", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


siegel_repeated_median.__doc__ = """
Name:
    Siegel Repeated Median

Description:
    Median across bars of each bar’s median slope to all other bars.

Sources:
    Siegel repeated median estimator.

Formula:
    For each i take the median of (close[j] - close[i])/(j - i) over j unequal to i. Report
    the median of these slopes.

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Robust price change per bar, positive for rising trends.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: siegel_repeated_median on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    siegel_repeated_median:
        Robust price change per bar, positive for rising trends.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.siegel_repeated_median(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.siegel_repeated_median(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("siegel_repeated_median", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The independent variable advances one unit per candle.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(siegel_repeated_median)


if __name__ == "__main__":
    test()
