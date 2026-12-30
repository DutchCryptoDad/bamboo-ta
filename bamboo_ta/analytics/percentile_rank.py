"""Closed-bar percentile rank."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def percentile_rank(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """One-based average tie rank of the current observation divided by window size."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = close.rolling(length).rank(method="average", pct=True)
    offset = get_offset(offset)
    result = core.output(result, close.index, "percentile_rank", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


percentile_rank.__doc__ = """
Name:
    Percentile Rank

Description:
    One-based average tie rank of the current observation divided by window size.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    result = close.rolling(length).rank(method='average', pct=True)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    One indicates a unique window high.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: percentile_rank on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    percentile_rank:
        One indicates a unique window high.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.percentile_rank(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.percentile_rank(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percentile_rank", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(percentile_rank)


if __name__ == "__main__":
    test()
