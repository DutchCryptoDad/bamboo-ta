"""Closed-bar biweight midvariance."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def biweight_midvariance(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Tukey biweight midvariance. For median residuals d retain u = d/(9 MAD) inside (-1,1). Divide n sum[d²(1-u²)^4] by sum[(1-u²)(1-5u²)]²."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.biweight)
    offset = get_offset(offset)
    result = core.output(result, close.index, "biweight_midvariance", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


biweight_midvariance.__doc__ = """
Name:
    Biweight Midvariance

Description:
    Tukey biweight midvariance. For median residuals d retain u = d/(9 MAD) inside (-1,1).
    Divide n sum[d²(1-u²)^4] by sum[(1-u²)(1-5u²)]².

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    result = windows(close, length, biweight)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Robust squared dispersion, undefined when MAD vanishes.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: biweight_midvariance on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    biweight_midvariance:
        Robust squared dispersion, undefined when MAD vanishes.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.biweight_midvariance(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.biweight_midvariance(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("biweight_midvariance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(biweight_midvariance)


if __name__ == "__main__":
    test()
