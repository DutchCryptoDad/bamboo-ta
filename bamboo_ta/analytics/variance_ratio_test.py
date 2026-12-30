"""Closed-bar variance ratio test."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def variance_ratio_test(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Estimate the overlapping four-bar variance ratio using sample variances."""
    length = core.count(length, 5)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.log(close).diff()
    multi = r.rolling(4).sum()
    result = core.ratio(multi.rolling(length - 3).var(), 4 * r.rolling(length).var())
    offset = get_offset(offset)
    result = core.output(result, close.index, "variance_ratio_test", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


variance_ratio_test.__doc__ = """
Name:
    Variance Ratio Test

Description:
    Estimate the overlapping four-bar variance ratio using sample variances.

Sources:
    Lo and MacKinlay variance ratio concept with a simple sample estimator and no bias
    adjustment.

Formula:
    r = log(close).diff()
    multi = r.rolling(4).sum()
    result = ratio(multi.rolling(length - 3).var(), 4 * r.rolling(length).var())

Availability:
    Requires 31 positive closes by default. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    One is the random-walk reference. Output is a ratio, not a significance level.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 5. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: variance_ratio_test on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    variance_ratio_test:
        One is the random-walk reference. Output is a ratio, not a significance level.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.variance_ratio_test(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.variance_ratio_test(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("variance_ratio_test", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(variance_ratio_test)


if __name__ == "__main__":
    test()
