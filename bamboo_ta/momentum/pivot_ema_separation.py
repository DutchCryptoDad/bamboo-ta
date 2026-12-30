"""Closed-candle Pivot Ema Separation calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pivot_ema_separation(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 8,
    slow: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize the sum of three pivot EMA gaps by typical price. The middle EMA cancels algebraically."""
    positive(fast=fast, slow=slow)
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
    price = (high + low + close) / 3
    value = 10 * ratio(ema(price, fast) - ema(price, slow), price)
    result = pd.DataFrame({"pes_value": value}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pivot_ema_separation.__doc__ = """
Name:
    Pivot Ema Separation

Description:
    Normalize the sum of three pivot EMA gaps by typical price. The middle EMA cancels
    algebraically.

Sources:
    PivotBoss - Oscillator by adiwajshing, Pine v4, revision 210647 (MPL-2.0).
    https://www.tradingview.com/script/bQSUXJDp/

Formula:
    price = (high + low + close) / 3
    value = 10 * ratio(ema(price, fast) - ema(price, slow), price)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pes_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Normalize the sum of three pivot EMA gaps by typical price. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 8.
    - slow (int): Slow in bars. Default is 21.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pes_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pes_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pes_value']] = bta.pivot_ema_separation(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.pivot_ema_separation(fast=10, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_ema_separation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pivot_ema_separation)


if __name__ == "__main__":
    test()
