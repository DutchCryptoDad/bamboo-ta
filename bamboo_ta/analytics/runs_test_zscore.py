"""Closed-bar runs test zscore."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def runs_test_zscore(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Standardize the number of runs of return signs, omitting flat changes. Expected runs are 1 + 2UD/N and variance is (2UD/N)(2UD/N - 1)/(N - 1)."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close.diff(), length, core.run_score)
    offset = get_offset(offset)
    result = core.output(result, close.index, "runs_test_zscore", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


runs_test_zscore.__doc__ = """
Name:
    Runs Test Zscore

Description:
    Standardize the number of runs of return signs, omitting flat changes. Expected runs are 1
    + 2UD/N and variance is (2UD/N)(2UD/N - 1)/(N - 1).

Sources:
    Wald-Wolfowitz runs statistic for a binary sequence.

Formula:
    result = windows(close.diff(), length, run_score)

Availability:
    Requires 31 closes by default and nonzero run variance. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Negative values indicate unusually long runs.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: runs_test_zscore on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    runs_test_zscore:
        Negative values indicate unusually long runs.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.runs_test_zscore(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.runs_test_zscore(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("runs_test_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(runs_test_zscore)


if __name__ == "__main__":
    test()
