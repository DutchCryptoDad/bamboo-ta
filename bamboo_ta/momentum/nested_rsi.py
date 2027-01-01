"""Closed-candle Nested Rsi calculation."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def nested_rsi(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Apply the same Wilder RSI successively to price, its RSI and the next oscillator."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    base = rsi(close, length)
    double = rsi(base, length)
    triple = rsi(double, length)
    result = pd.DataFrame(
        {"nrsi_base": base, "nrsi_double": double, "nrsi_triple": triple}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


nested_rsi.__doc__ = """
Name:
    Nested Rsi

Description:
    Apply the same Wilder RSI successively to price, its RSI and the next oscillator.

Sources:
    RSI/Momentum derivatives by dardygook, Pine v4, revision 225327 (MPL-2.0).
    https://www.tradingview.com/script/oCWdkZ2r/

Formula:
    base = rsi(close, length)
    double = rsi(base, length)
    triple = rsi(double, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: nrsi_base=14, nrsi_double=28, nrsi_triple=42.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Apply the same Wilder RSI successively to price, its RSI and the next oscillator. Read the
    current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns nrsi_base, nrsi_double, nrsi_triple.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    nrsi_base:
        Value of base on the current candle.
    nrsi_double:
        Value of double on the current candle.
    nrsi_triple:
        Value of triple on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['nrsi_base', 'nrsi_double', 'nrsi_triple']] = bta.nested_rsi(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.nested_rsi(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("nested_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(nested_rsi)


if __name__ == "__main__":
    test()
