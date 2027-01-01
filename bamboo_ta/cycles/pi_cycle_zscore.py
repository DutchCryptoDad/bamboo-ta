"""Closed-candle Pi Cycle Zscore calculation."""

import pandas as pd

from bamboo_ta._pine_series import standard
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pi_cycle_zscore(
    close: pd.Series,
    length: int = 100,
    fast: int = 111,
    slow: int = 350,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Standardize the short to long EMA ratio and cap both tails at 2.99."""
    positive(length=length, fast=fast, slow=slow)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    relative = ratio(ema(close, fast), ema(close, slow))
    value = standard(relative, length).clip(-2.99, 2.99)
    result = pd.DataFrame({"picz_value": value}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pi_cycle_zscore.__doc__ = """
Name:
    Pi Cycle Zscore

Description:
    Standardize the short to long EMA ratio and cap both tails at 2.99.

Sources:
    Z-Scored Pi Cycle Top & Bottom by WetDog69, Pine v5, revision 197948 (MPL-2.0).
    https://www.tradingview.com/script/QQsnOOgC/

Formula:
    relative = ratio(ema(close, fast), ema(close, slow))
    value = standard(relative, length).clip(-2.99, 2.99)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: picz_value=99.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Standardize the short to long EMA ratio and cap both tails at 2.99. Read the current row
    before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - fast (int): Fast in bars. Default is 111.
    - slow (int): Slow in bars. Default is 350.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns picz_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    picz_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['picz_value']] = bta.pi_cycle_zscore(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.pi_cycle_zscore(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pi_cycle_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pi_cycle_zscore)


if __name__ == "__main__":
    test()
