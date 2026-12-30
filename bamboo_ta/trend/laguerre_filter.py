"""Closed-candle Laguerre Filter calculation."""

import pandas as pd

from bamboo_ta._chart_windows import laguerre_start, laguerre_step
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def laguerre_filter(
    high: pd.Series,
    low: pd.Series,
    weight: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Filter the midpoint through four zero-seeded Laguerre stages and weight the inner pair twice by default."""
    positive(weight=weight)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    price = (high + low) / 2
    initial = laguerre_start(price)
    second = laguerre_step(initial, 0.8)
    third = laguerre_step(second, 0.8)
    fourth = laguerre_step(third, 0.9)
    value = (initial + weight * second + weight * third + fourth) / (2 + 2 * weight)
    result = pd.DataFrame({"lagf_value": value}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


laguerre_filter.__doc__ = """
Name:
    Laguerre Filter

Description:
    Filter the midpoint through four zero-seeded Laguerre stages and weight the inner pair
    twice by default.

Sources:
    Laguerre Filter by samsmilesam, Pine v4, revision 5053 (MPL-2.0).
    https://www.tradingview.com/script/sb1yuQme/

Formula:
    price = (high + low) / 2
    initial = laguerre_start(price)
    second = laguerre_step(initial, 0.8)
    third = laguerre_step(second, 0.8)
    fourth = laguerre_step(third, 0.9)
    value = (initial + weight * second + weight * third + fourth) / (2 + 2 * weight)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: lagf_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Filter the midpoint through four zero-seeded Laguerre stages and weight the inner pair
    twice by default. Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - weight (int): Inner stage weight. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lagf_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lagf_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lagf_value']] = bta.laguerre_filter(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.laguerre_filter(weight=3, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("laguerre_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(laguerre_filter)


if __name__ == "__main__":
    test()
