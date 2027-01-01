"""Closed-bar volatility of volatility."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volatility_of_volatility(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Sample deviation of the trailing sample deviation of log returns."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.log(close).diff().rolling(length).std().rolling(length).std()
    offset = get_offset(offset)
    result = core.output(result, close.index, "volatility_of_volatility", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volatility_of_volatility.__doc__ = """
Name:
    Volatility Of Volatility

Description:
    Sample deviation of the trailing sample deviation of log returns.

Sources:
    OHLC range estimators and realized variation definitions, expressed in unannualized units.

Formula:
    result = log(close).diff().rolling(length).std().rolling(length).std()

Availability:
    Requires 40 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Large values suggest unstable volatility.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volatility_of_volatility on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volatility_of_volatility:
        Large values suggest unstable volatility.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volatility_of_volatility(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volatility_of_volatility(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_of_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_of_volatility)


if __name__ == "__main__":
    test()
