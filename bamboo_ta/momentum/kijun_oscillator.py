"""Closed-candle Kijun Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def kijun_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 26,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize distance from the rolling high-low midpoint by the sum of close and midpoint."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    mid = (highest(high, length) + lowest(low, length)) / 2
    value = ratio(close - mid, close + mid)
    result = pd.DataFrame({"kjo_value": value}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


kijun_oscillator.__doc__ = """
Name:
    Kijun Oscillator

Description:
    Normalize distance from the rolling high-low midpoint by the sum of close and midpoint.

Sources:
    Kijun Oscillator [-W-] by wental, Pine v4, revision 211597 (MPL-2.0).
    https://www.tradingview.com/script/cFLR2SAH/

Formula:
    mid = (highest(high, length) + lowest(low, length)) / 2
    value = ratio(close - mid, close + mid)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: kjo_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Normalize distance from the rolling high-low midpoint by the sum of close and midpoint.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 26.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns kjo_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    kjo_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['kjo_value']] = bta.kijun_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.kijun_oscillator(length=28, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kijun_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(kijun_oscillator)


if __name__ == "__main__":
    test()
