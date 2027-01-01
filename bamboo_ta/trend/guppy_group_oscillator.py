"""Closed-candle Guppy Group Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def guppy_group_oscillator(
    close: pd.Series,
    fast: int = 3,
    slow: int = 60,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the mean of each five-EMA group as a percentage of close. Parameters set the outermost periods."""
    positive(fast=fast, slow=slow)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    quick = (ema(close, fast) + ema(close, 5) + ema(close, 8) + ema(close, 10) + ema(close, 15)) / 5
    smooth = (
        ema(close, 30) + ema(close, 35) + ema(close, 40) + ema(close, 50) + ema(close, slow)
    ) / 5
    value = 100 * ratio(quick - smooth, close)
    result = pd.DataFrame(
        {"ggo_quick": quick, "ggo_smooth": smooth, "ggo_value": value}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


guppy_group_oscillator.__doc__ = """
Name:
    Guppy Group Oscillator

Description:
    Compare the mean of each five-EMA group as a percentage of close. Parameters set the
    outermost periods.

Sources:
    GMMA Toolkit [QuantVue] by QuantVue, Pine v5, revision 213338 (MPL-2.0).
    https://www.tradingview.com/script/dnQYdNkt/

Formula:
    quick = (ema(close, fast) + ema(close, 5) + ema(close, 8) + ema(close, 10) + ema(close,
    15)) / 5
    smooth = (ema(close, 30) + ema(close, 35) + ema(close, 40) + ema(close, 50) + ema(close,
    slow)) / 5
    value = 100 * ratio(quick - smooth, close)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: ggo_quick=0, ggo_smooth=0, ggo_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare the mean of each five-EMA group as a percentage of close. Read the current row
    before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 3.
    - slow (int): Slow in bars. Default is 60.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ggo_quick, ggo_smooth, ggo_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ggo_quick:
        Value of quick on the current candle.
    ggo_smooth:
        Value of smooth on the current candle.
    ggo_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ggo_quick', 'ggo_smooth', 'ggo_value']] = bta.guppy_group_oscillator(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.guppy_group_oscillator(fast=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("guppy_group_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(guppy_group_oscillator)


if __name__ == "__main__":
    test()
