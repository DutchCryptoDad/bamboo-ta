"""Closed-bar rolling hurst rs."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_hurst_rs(
    close: pd.Series,
    length: int = 64,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Estimate scaling of log returns over six logarithmic block sizes from four bars to length. Regress log mean rescaled range on log block size, using sample deviations."""
    length = core.count(length, 16)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        core.log(close).diff(), length, lambda a: core.scale_exponent(a, dfa=False)
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_hurst_rs", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_hurst_rs.__doc__ = """
Name:
    Rolling Hurst R/S

Description:
    Estimate scaling of log returns over six logarithmic block sizes from four bars to length.
    Regress log mean rescaled range on log block size, using sample deviations.

Sources:
    Hurst rescaled range statistic, with a trailing log-log fit across block sizes.

Formula:
    Within each block, cumulate demeaned log returns and divide the high-low span of the path
    by the sample standard deviation of returns. Average over whole blocks from the recent
    end. Fit log mean R/S on log block size.

Availability:
    Requires 65 positive closes by default and nondegenerate blocks. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Compare the slope with 0.5 for an independent-increment reference.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 16. Default is 64.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_hurst_rs on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_hurst_rs:
        Compare the slope with 0.5 for an independent-increment reference.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.rolling_hurst_rs(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_hurst_rs(length=66, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_hurst_rs", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_hurst_rs)


if __name__ == "__main__":
    test()
