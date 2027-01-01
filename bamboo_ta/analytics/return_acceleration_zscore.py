"""Closed-bar return acceleration zscore."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def return_acceleration_zscore(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Trailing sample z-score of the first difference of simple returns."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = core.distance(r.diff(), length)
    offset = get_offset(offset)
    result = core.output(result, close.index, "return_acceleration_zscore", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


return_acceleration_zscore.__doc__ = """
Name:
    Return Acceleration Zscore

Description:
    Trailing sample z-score of the first difference of simple returns.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = distance(r.diff(), length)

Availability:
    Requires 22 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive indicates above-average return acceleration.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: return_acceleration_zscore on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    return_acceleration_zscore:
        Positive indicates above-average return acceleration.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.return_acceleration_zscore(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.return_acceleration_zscore(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("return_acceleration_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(return_acceleration_zscore)


if __name__ == "__main__":
    test()
