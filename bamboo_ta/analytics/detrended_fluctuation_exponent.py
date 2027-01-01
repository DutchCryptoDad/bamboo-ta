"""Closed-bar detrended fluctuation exponent."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def detrended_fluctuation_exponent(
    close: pd.Series,
    length: int = 64,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Estimate scaling of log returns over six logarithmic block sizes from four bars to length. Regress log RMS detrended integrated fluctuations on log block size."""
    length = core.count(length, 16)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(
        core.log(close).diff(), length, lambda a: core.scale_exponent(a, dfa=True)
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "detrended_fluctuation_exponent", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


detrended_fluctuation_exponent.__doc__ = """
Name:
    Detrended Fluctuation Exponent

Description:
    Estimate scaling of log returns over six logarithmic block sizes from four bars to length.
    Regress log RMS detrended integrated fluctuations on log block size.

Sources:
    Peng et al. detrended fluctuation analysis with linear detrending.

Formula:
    Within each block, cumulate demeaned log returns and remove an OLS line. Pool squared
    residuals by size, take their root mean and regress its logarithm on log block size.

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
    pd.Series: detrended_fluctuation_exponent on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    detrended_fluctuation_exponent:
        Compare the slope with 0.5 for an independent-increment reference.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.detrended_fluctuation_exponent(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.detrended_fluctuation_exponent(length=66, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("detrended_fluctuation_exponent", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(detrended_fluctuation_exponent)


if __name__ == "__main__":
    test()
