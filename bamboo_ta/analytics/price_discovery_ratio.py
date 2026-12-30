"""Closed-bar price discovery ratio."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def price_discovery_ratio(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Distance beyond the preceding range as a fraction of its width."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    prior = close.shift().rolling(length)
    result = core.ratio(
        (close - prior.max()).clip(lower=0) + (prior.min() - close).clip(lower=0),
        prior.max() - prior.min(),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "price_discovery_ratio", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


price_discovery_ratio.__doc__ = """
Name:
    Price Discovery Ratio

Description:
    Distance beyond the preceding range as a fraction of its width.

Sources:
    Bamboo TA confirmed swing and price structure definitions.

Formula:
    prior = close.shift().rolling(length)
    result = ratio((close - prior.max()).clip(lower=0) + (prior.min() - close).clip(lower=0), prior.max() - prior.min())

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Zero for closes inside a nonconstant prior range.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: price_discovery_ratio on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    price_discovery_ratio:
        Zero for closes inside a nonconstant prior range.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.price_discovery_ratio(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.price_discovery_ratio(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_discovery_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A confirmed event belongs to the detection row, never to a past extreme.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_discovery_ratio)


if __name__ == "__main__":
    test()
