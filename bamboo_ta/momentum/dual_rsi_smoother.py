"""Closed-candle Dual Rsi Smoother calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dual_rsi_smoother(
    close: pd.Series,
    fast: int = 5,
    slow: int = 6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Amplify two smoothed RSI distances from 50 and clamp both to the oscillator range."""
    positive(fast=fast, slow=slow)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    quick = ((mean(rsi(close, fast), 6) - 50) * 1.25 + 50).clip(0, 100)
    smooth = ((mean(rsi(close, slow), 13) - 50) * 1.3 + 50).clip(0, 100)
    result = pd.DataFrame({"drsm_quick": quick, "drsm_smooth": smooth}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dual_rsi_smoother.__doc__ = """
Name:
    Dual Rsi Smoother

Description:
    Amplify two smoothed RSI distances from 50 and clamp both to the oscillator range.

Sources:
    Dual RSI Smoother by TheUltimator5, Pine v6, revision 200812 (MPL-2.0).
    https://www.tradingview.com/script/Sr1MRwbX/

Formula:
    quick = ((mean(rsi(close, fast), 6) - 50) * 1.25 + 50).clip(0, 100)
    smooth = ((mean(rsi(close, slow), 13) - 50) * 1.3 + 50).clip(0, 100)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: drsm_quick=10, drsm_smooth=18.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Amplify two smoothed RSI distances from 50 and clamp both to the oscillator range. Read
    the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 5.
    - slow (int): Slow in bars. Default is 6.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns drsm_quick, drsm_smooth.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    drsm_quick:
        Value of quick on the current candle.
    drsm_smooth:
        Value of smooth on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['drsm_quick', 'drsm_smooth']] = bta.dual_rsi_smoother(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.dual_rsi_smoother(fast=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dual_rsi_smoother", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dual_rsi_smoother)


if __name__ == "__main__":
    test()
