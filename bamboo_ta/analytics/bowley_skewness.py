"""Closed-bar bowley skewness."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def bowley_skewness(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Quartile skewness relative to the median using linear quantiles."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    rolling = close.rolling(length)
    lower = rolling.quantile(0.25)
    upper = rolling.quantile(0.75)
    result = core.ratio(upper + lower - 2 * rolling.median(), upper - lower)
    offset = get_offset(offset)
    result = core.output(result, close.index, "bowley_skewness", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


bowley_skewness.__doc__ = """
Name:
    Bowley Skewness

Description:
    Quartile skewness relative to the median using linear quantiles.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    rolling = close.rolling(length)
    lower = rolling.quantile(0.25)
    upper = rolling.quantile(0.75)
    result = ratio(upper + lower - 2 * rolling.median(), upper - lower)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Positive values indicate a wider upper half.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: bowley_skewness on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    bowley_skewness:
        Positive values indicate a wider upper half.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.bowley_skewness(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.bowley_skewness(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bowley_skewness", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bowley_skewness)


if __name__ == "__main__":
    test()
