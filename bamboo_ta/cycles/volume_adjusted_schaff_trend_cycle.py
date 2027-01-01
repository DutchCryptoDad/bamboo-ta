"""Closed-candle Volume Adjusted Schaff Trend Cycle calculations."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_adjusted_schaff_trend_cycle(
    close: pd.Series,
    volume: pd.Series,
    length: int = 12,
    fast: int = 26,
    slow: int = 50,
    factor: float = 0.5,
    volume_length: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the stochastic cycle of momentum weighted by relative volume."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    bounded(factor, 0)
    positive(volume_length=volume_length)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    bounded(factor, 0, 1)

    def stoch(x):
        bottom = lowest(x, length)
        return ratio(100 * (x - bottom), highest(x, length) - bottom).ffill().fillna(0.0)

    spread = (ema(close, fast) - ema(close, slow)) * ratio(volume, mean(volume, volume_length))
    second = stoch(ema(stoch(spread), length))
    values = (second.ewm(alpha=factor, adjust=False).mean() if factor else second * 0.0,)
    result = pd.DataFrame(dict(zip(["vastc_value"], values, strict=True)), index=close.index)
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_adjusted_schaff_trend_cycle.__doc__ = """
Name:
    Volume Adjusted Schaff Trend Cycle

Description:
    Measure the stochastic cycle of momentum weighted by relative volume.

Sources:
    Volume-Adjusted Schaff Trend Cycle (VASTC) by nathanfarmer, Pine v5, revision 224127 (MPL-2.0).
    https://www.tradingview.com/script/nBBpGrzT-Volume-Adjusted-Schaff-Trend-Cycle-VASTC/

Formula:
    Scale the EMA spread by volume divided by its full mean. Apply two trailing stochastic
    transforms with an EMA between them. Hold the last score for a flat span, initially zero.
    Smooth with factor from zero on the first candle.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Volume adjusted cycle score from zero to one hundred. Compare consecutive valid
    observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Main lookback in bars. Default is 12.
    - fast (int): Short window. Default is 26.
    - slow (int): Long window. Default is 50.
    - factor (float): Non-negative scale factor. Default is 0.5.
    - volume_length (int): Volume length period. Default is 12.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vastc_value. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    vastc_value:
        Volume adjusted cycle score from zero to one hundred.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vastc_value']] = bta.volume_adjusted_schaff_trend_cycle(df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.volume_adjusted_schaff_trend_cycle(df['close'], df['volume'])
    feature = result['vastc_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.volume_adjusted_schaff_trend_cycle(length=14, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_adjusted_schaff_trend_cycle", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_adjusted_schaff_trend_cycle)


if __name__ == "__main__":
    test()
