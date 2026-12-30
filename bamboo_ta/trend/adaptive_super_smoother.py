"""Closed-candle Adaptive Super Smoother calculation."""

import pandas as pd

from bamboo_ta._chart_windows import two_pole, variable_mean
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adaptive_super_smoother(
    close: pd.Series,
    length: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Map price-change volatility to a 14 to 50 bar EMA and blend with a three-bar two-pole filter using ten-bar efficiency."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    volatility = deviation(close - close.shift(), length)
    average = mean(volatility, length)
    position = ratio(volatility - 0.25 * average, 1.5 * average).fillna(0.0).clip(0, 1)
    period = 50 - 36 * position
    adaptive = variable_mean(close, period)
    smooth = two_pole(adaptive)
    efficiency = ratio(
        abs(close - close.shift(10)), 10 * mean(abs(close - close.shift()), 10)
    ).fillna(0.0)
    weight = 0.3 + 0.7 * efficiency
    trend = weight * adaptive + (1 - weight) * smooth
    result = pd.DataFrame(
        {"assm_adaptive": adaptive, "assm_smooth": smooth, "assm_trend": trend}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adaptive_super_smoother.__doc__ = """
Name:
    Adaptive Super Smoother

Description:
    Map price-change volatility to a 14 to 50 bar EMA and blend with a three-bar two-pole
    filter using ten-bar efficiency.

Sources:
    Adaptive SuperSmoother [SchizoQuant] by SchizoQuant, Pine v6, revision 168927 (MPL-2.0).
    https://www.tradingview.com/script/1FcI9kpF/

Formula:
    volatility = deviation(close - close.shift(), length)
    average = mean(volatility, length)
    position = ratio(volatility - 0.25 * average, 1.5 * average).fillna(0.0).clip(0, 1)
    period = 50 - 36 * position
    adaptive = variable_mean(close, period)
    smooth = two_pole(adaptive)
    efficiency = ratio(abs(close - close.shift(10)), 10 * mean(abs(close - close.shift()),
    10)).fillna(0.0)
    weight = 0.3 + 0.7 * efficiency
    trend = weight * adaptive + (1 - weight) * smooth

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: assm_adaptive=0, assm_smooth=0, assm_trend=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Map price-change volatility to a 14 to 50 bar EMA and blend with a three-bar two-pole
    filter using ten-bar efficiency. Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 9.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns assm_adaptive, assm_smooth, assm_trend.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    assm_adaptive:
        Value of adaptive on the current candle.
    assm_smooth:
        Value of smooth on the current candle.
    assm_trend:
        Value of trend on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['assm_adaptive', 'assm_smooth', 'assm_trend']] = bta.adaptive_super_smoother(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.adaptive_super_smoother(length=11, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adaptive_super_smoother", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adaptive_super_smoother)


if __name__ == "__main__":
    test()
