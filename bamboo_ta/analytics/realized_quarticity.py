"""Closed-bar realized quarticity."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def realized_quarticity(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Realized quarticity from the sum of fourth powers of log returns."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = length / 3 * core.log(close).diff().pow(4).rolling(length).sum()
    offset = get_offset(offset)
    result = core.output(result, close.index, "realized_quarticity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


realized_quarticity.__doc__ = """
Name:
    Realized Quarticity

Description:
    Realized quarticity from the sum of fourth powers of log returns.

Sources:
    OHLC range estimators and realized variation definitions, expressed in unannualized units.

Formula:
    result = length / 3 * log(close).diff().pow(4).rolling(length).sum()

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Large moves have disproportionate influence.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing observations. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: realized_quarticity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    realized_quarticity:
        Large moves have disproportionate influence.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.realized_quarticity(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.realized_quarticity(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("realized_quarticity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(realized_quarticity)


if __name__ == "__main__":
    test()
