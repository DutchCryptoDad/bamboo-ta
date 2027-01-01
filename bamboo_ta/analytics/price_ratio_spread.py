"""Closed-bar price ratio spread."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def price_ratio_spread(
    close: pd.Series,
    benchmark: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Ratio of synchronized asset and benchmark prices."""
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            benchmark,
        )
    ):
        return None
    if not core.validate(close, benchmark):
        return None
    close = core.clean(close)
    benchmark = core.clean(benchmark)
    result = core.ratio(close, benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "price_ratio_spread", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


price_ratio_spread.__doc__ = """
Name:
    Price Ratio Spread

Description:
    Ratio of synchronized asset and benchmark prices.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    result = ratio(close, benchmark)

Availability:
    First valid pair with nonzero denominator. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Units of benchmark per unit of asset under a common quote currency.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: price_ratio_spread on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    price_ratio_spread:
        Units of benchmark per unit of asset under a common quote currency.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.price_ratio_spread(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.price_ratio_spread(benchmark=benchmark, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_ratio_spread", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_ratio_spread)


if __name__ == "__main__":
    test()
