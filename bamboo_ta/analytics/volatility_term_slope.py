"""Closed-bar volatility term slope."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volatility_term_slope(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Subtract short sample volatility from twice-window sample volatility."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = (
        core.log(close).diff().rolling(length * 2).std()
        - core.log(close).diff().rolling(length).std()
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "volatility_term_slope", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volatility_term_slope.__doc__ = """
Name:
    Volatility Term Slope

Description:
    Subtract short sample volatility from twice-window sample volatility.

Sources:
    OHLC range estimators and realized variation definitions, expressed in unannualized units.

Formula:
    result = log(close).diff().rolling(length * 2).std() - log(close).diff().rolling(length).std()

Availability:
    Requires 41 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive values indicate calmer recent trading.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volatility_term_slope on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volatility_term_slope:
        Positive values indicate calmer recent trading.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volatility_term_slope(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volatility_term_slope(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_term_slope", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_term_slope)


if __name__ == "__main__":
    test()
