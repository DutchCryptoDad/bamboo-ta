"""Closed-bar log price spread."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def log_price_spread(
    close: pd.Series,
    benchmark: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Difference of log prices using a unit hedge."""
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
    result = core.log(close) - core.log(benchmark)
    offset = get_offset(offset)
    result = core.output(result, close.index, "log_price_spread", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


log_price_spread.__doc__ = """
Name:
    Log Price Spread

Description:
    Difference of log prices using a unit hedge.

Sources:
    Two-price spreads and least-squares hedge statistics.

Formula:
    result = log(close) - log(benchmark)

Availability:
    First strictly positive price pair. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    A widening spread indicates relative appreciation.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: log_price_spread on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    log_price_spread:
        A widening spread indicates relative appreciation.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.log_price_spread(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.log_price_spread(benchmark=benchmark, offset=1, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("log_price_spread", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Estimate levels only on synchronized, consistently adjusted series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(log_price_spread)


if __name__ == "__main__":
    test()
