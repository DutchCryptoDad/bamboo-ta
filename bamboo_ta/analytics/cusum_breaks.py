"""Closed-bar cusum breaks."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def cusum_breaks(
    close: pd.Series,
    length: int = 20,
    limit: float = 5.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Accumulate log returns standardized by the previous window. Apply two-sided CUSUM with a half-standard-deviation allowance."""
    length = core.count(length, 4)
    core.number(limit, "limit", False)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.change_test(core.log(close).diff(), length, limit, page=False)
    offset = get_offset(offset)
    result = core.output(result, close.index, "cusum_breaks", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


cusum_breaks.__doc__ = """
Name:
    Cusum Breaks

Description:
    Accumulate log returns standardized by the previous window. Apply two-sided CUSUM with a
    half-standard-deviation allowance.

Sources:
    Bamboo TA trailing variants of rescaled range, fluctuation, run and change statistics.

Formula:
    result = change_test(log(close).diff(), length, limit, page=False)

Availability:
    Requires 22 closes and nonconstant prior returns. Read at the current close. Undefined
    ratios remain missing before optional filling.

Interpretation:
    A threshold crossing emits +1 for a positive change or -1 for a negative change and resets
    the sums. Zero means no alarm.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 20.
    - limit (float): Positive alarm level. Default is 5.0.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: cusum_breaks on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    cusum_breaks:
        A threshold crossing emits +1 for a positive change or -1 for a negative change and resets
        the sums. Zero means no alarm.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.cusum_breaks(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.cusum_breaks(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cusum_breaks", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cusum_breaks)


if __name__ == "__main__":
    test()
