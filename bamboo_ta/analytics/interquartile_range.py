"""Closed-bar interquartile range."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def interquartile_range(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Difference between linear upper and lower quartiles."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    rolling = close.rolling(length)
    lower = rolling.quantile(0.25)
    upper = rolling.quantile(0.75)
    result = upper - lower
    offset = get_offset(offset)
    result = core.output(result, close.index, "interquartile_range", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


interquartile_range.__doc__ = """
Name:
    Interquartile Range

Description:
    Difference between linear upper and lower quartiles.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    rolling = close.rolling(length)
    lower = rolling.quantile(0.25)
    upper = rolling.quantile(0.75)
    result = upper - lower

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Width of the middle half of observations.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: interquartile_range on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    interquartile_range:
        Width of the middle half of observations.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.interquartile_range(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.interquartile_range(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("interquartile_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(interquartile_range)


if __name__ == "__main__":
    test()
