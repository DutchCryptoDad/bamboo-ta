"""Closed-bar congestion density."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def congestion_density(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Average candle span divided by total window span."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
        )
    ):
        return None
    if not core.validate(high, low):
        return None
    high = core.clean(high)
    low = core.clean(low)
    result = core.ratio(
        (high - low).rolling(length).mean(), high.rolling(length).max() - low.rolling(length).min()
    )
    offset = get_offset(offset)
    result = core.output(result, high.index, "congestion_density", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


congestion_density.__doc__ = """
Name:
    Congestion Density

Description:
    Average candle span divided by total window span.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    result = ratio((high - low).rolling(length).mean(), high.rolling(length).max() - low.rolling(length).min())

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    High values suggest overlapping ranges.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: congestion_density on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    congestion_density:
        High values suggest overlapping ranges.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.congestion_density(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.congestion_density(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("congestion_density", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(congestion_density)


if __name__ == "__main__":
    test()
