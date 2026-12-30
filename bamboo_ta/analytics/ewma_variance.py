"""Closed-bar ewma variance."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def ewma_variance(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """EWMA of squared log returns seeded at the first return, alpha 2/(length+1)."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.log(close).diff().pow(2).ewm(span=length, adjust=False, min_periods=length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "ewma_variance", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


ewma_variance.__doc__ = """
Name:
    EWMA Variance

Description:
    EWMA of squared log returns seeded at the first return, alpha 2/(length+1).

Sources:
    OHLC range estimators and realized variation definitions, expressed in unannualized units.

Formula:
    result = log(close).diff().pow(2).ewm(span=length, adjust=False, min_periods=length).mean()

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    A zero-mean conditional variance proxy.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Smoothing span or filter period in bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: ewma_variance on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    ewma_variance:
        A zero-mean conditional variance proxy.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.ewma_variance(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.ewma_variance(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ewma_variance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ewma_variance)


if __name__ == "__main__":
    test()
