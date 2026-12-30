"""Closed-candle Price Acceleration Convergence calculation."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_acceleration_convergence(
    close: pd.Series,
    length: int = 14,
    fast: int = 6,
    slow: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare centered Wilder averages of triple RSI and double their spread."""
    positive(length=length, fast=fast, slow=slow)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    base = rsi(rsi(rsi(close, length), length), length)
    quick = seeded_rma(base, fast) - 50
    smooth = seeded_rma(base, slow) - 50
    value = 2 * (quick - smooth)
    result = pd.DataFrame(
        {"pacd_quick": quick, "pacd_smooth": smooth, "pacd_value": value}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_acceleration_convergence.__doc__ = """
Name:
    Price Acceleration Convergence

Description:
    Compare centered Wilder averages of triple RSI and double their spread.

Sources:
    Price Acceleration Convergence Divergence [PACD] by dardygook, Pine v4, revision 182526 (MPL-2.0).
    https://www.tradingview.com/script/D9fEE9pV/

Formula:
    base = rsi(rsi(rsi(close, length), length), length)
    quick = seeded_rma(base, fast) - 50
    smooth = seeded_rma(base, slow) - 50
    value = 2 * (quick - smooth)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pacd_quick=47, pacd_smooth=55, pacd_value=55.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare centered Wilder averages of triple RSI and double their spread. Read the current
    row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - fast (int): Fast in bars. Default is 6.
    - slow (int): Slow in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pacd_quick, pacd_smooth, pacd_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pacd_quick:
        Value of quick on the current candle.
    pacd_smooth:
        Value of smooth on the current candle.
    pacd_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pacd_quick', 'pacd_smooth', 'pacd_value']] = bta.price_acceleration_convergence(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.price_acceleration_convergence(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_acceleration_convergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_acceleration_convergence)


if __name__ == "__main__":
    test()
