"""Closed-bar risk adjusted momentum."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def risk_adjusted_momentum(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Mean divided by sample deviation of simple returns without annualization."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = core.ratio(r.rolling(length).mean(), r.rolling(length).std())
    offset = get_offset(offset)
    result = core.output(result, close.index, "risk_adjusted_momentum", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


risk_adjusted_momentum.__doc__ = """
Name:
    Risk Adjusted Momentum

Description:
    Mean divided by sample deviation of simple returns without annualization.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = ratio(r.rolling(length).mean(), r.rolling(length).std())

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Signed return per unit of realized risk.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: risk_adjusted_momentum on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    risk_adjusted_momentum:
        Signed return per unit of realized risk.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.risk_adjusted_momentum(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.risk_adjusted_momentum(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("risk_adjusted_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(risk_adjusted_momentum)


if __name__ == "__main__":
    test()
