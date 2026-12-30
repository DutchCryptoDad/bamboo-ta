"""RedK Relative Dual ROC for closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio, weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def redk_relative_dual_roc(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 5,
    slow: int = 15,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare percentage velocity across two horizons in units per candle."""
    positive(fast=fast, slow=slow, smooth=smooth)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Divide HLC3 percentage change by its lag, then use a linear WMA.
    price = (high + low + close) / 3

    def velocity(period: int) -> pd.Series:
        previous = price.shift(period)
        return weighted(ratio(100 * (price - previous), previous) / period, smooth)

    values = velocity(fast), velocity(slow)
    result = pd.DataFrame(
        dict(zip(["rroc_fast", "rroc_slow"], values, strict=True)), index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


redk_relative_dual_roc.__doc__ = """
Name:
    RedK Relative Dual ROC

Description:
    Compare percentage velocity across two horizons in units per candle.

Sources:
    RedK_Relative (Dual) Rate Of Change v1 - RROC v1 by RedKTrader, Pine v4, revision 177221 (MPL-2.0).
    https://www.tradingview.com/script/8TTfYuYu-RedK-Relative-Dual-Rate-Of-Change-v1-RROC-v1/

Formula:
    Divide HLC3 percentage change by its lag, then use a linear WMA. Each line needs lag plus
    smooth candles.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Short horizon velocity. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - fast (int): Fast lookback. Default is 5.
    - slow (int): Slow lookback. Default is 15.
    - smooth (int): Smoothing period. Default is 3.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rroc_fast, rroc_slow. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    rroc_fast:
        Short horizon velocity.
    rroc_slow:
        Long horizon velocity.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rroc_fast', 'rroc_slow']] = bta.redk_relative_dual_roc(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.redk_relative_dual_roc(df['high'], df['low'], df['close'])
    feature = result['rroc_fast']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.redk_relative_dual_roc(fast=7, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("redk_relative_dual_roc", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(redk_relative_dual_roc)


if __name__ == "__main__":
    test()
