"""Normalized Jurik Moving Average for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def normalized_jurik_moving_average(
    close: pd.Series,
    length: int = 14,
    window: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Read standardized displacement of the source smoother and its zero crossings."""
    positive(length=length, window=window)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Despite the source title, the exact update uses alpha 2/(length+1), equivalent to a first-close EMA.
    smoothed = ema(close, length)
    score = ratio(smoothed - mean(smoothed, window), deviation(smoothed, window))
    values = score, cross_up(score), cross_down(score)
    result = pd.DataFrame(
        dict(zip(["njma_z", "njma_up", "njma_down"], values, strict=True)), index=close.index
    )
    for label in ["njma_up", "njma_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


normalized_jurik_moving_average.__doc__ = """
Name:
    Normalized Jurik Moving Average

Description:
    Read standardized displacement of the source smoother and its zero crossings.

Sources:
    Normalized Jurik Moving Average [QuantAlgo] by QuantAlgo, Pine v6, revision 203719 (MPL-2.0).
    https://www.tradingview.com/script/VOMyCjDm-Normalized-Jurik-Moving-Average-QuantAlgo/

Formula:
    Despite the source title, the exact update uses alpha 2/(length+1), equivalent to a first-
    close EMA. Subtract the trailing mean and divide by population deviation after window
    samples.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Z-score of the EMA. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 14.
    - window (int): Secondary trailing window. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns njma_z, njma_up, njma_down. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    njma_z:
        Z-score of the EMA.
    njma_up:
        Upward zero crossing.
    njma_down:
        Downward zero crossing.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['njma_z', 'njma_up', 'njma_down']] = bta.normalized_jurik_moving_average(df['close'])

    # Method 2: Inspect one output
    result = bta.normalized_jurik_moving_average(df['close'])
    feature = result['njma_z']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.normalized_jurik_moving_average(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("normalized_jurik_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['njma_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(normalized_jurik_moving_average)


if __name__ == "__main__":
    test()
