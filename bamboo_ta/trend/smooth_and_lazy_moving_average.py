"""Smooth And Lazy Moving Average for closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, weighted
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def smooth_and_lazy_moving_average(
    close: pd.Series,
    length: int = 10,
    smooth: int = 3,
    window: int = 5,
    multiplier: float = 0.3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Limit outlier influence before smoothing a moving average."""
    positive(length=length, smooth=smooth, window=window)
    bounded(multiplier, 0)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Clip close at WMA plus or minus population deviation times multiplier once the clipping window fills.
    center = weighted(close, window)
    width = multiplier * deviation(close, window)
    clean = close.clip(center - width, center + width)
    line = weighted(weighted(clean, length), smooth)
    rising = line.diff() > 0
    previous = rising.shift(fill_value=False)
    values = line, rising & ~previous, ~rising & previous
    result = pd.DataFrame(
        dict(zip(["salma_line", "salma_up", "salma_down"], values, strict=True)), index=close.index
    )
    for label in ["salma_up", "salma_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


smooth_and_lazy_moving_average.__doc__ = """
Name:
    Smooth And Lazy Moving Average

Description:
    Limit outlier influence before smoothing a moving average.

Sources:
    RedK Smooth And Lazy Moving Average (SALMA) by RedKTrader, Pine v5, revision 189892 (MPL-2.0).
    https://www.tradingview.com/script/JWdrXD3I-RedK-Smooth-And-Lazy-Moving-Average-SALMA/

Formula:
    Clip close at WMA plus or minus population deviation times multiplier once the clipping
    window fills. Smooth twice using linear weights. Optional unrelated overlays are omitted.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Filtered average after length plus smooth minus one bars. Read flags on the bar that
    confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 10.
    - smooth (int): Smoothing period. Default is 3.
    - window (int): Secondary trailing window. Default is 5.
    - multiplier (float): Width or scale coefficient. Default is 0.3.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns salma_line, salma_up, salma_down. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    salma_line:
        Filtered average after length plus smooth minus one bars.
    salma_up:
        Start of increasing slope.
    salma_down:
        End of increasing slope.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['salma_line', 'salma_up', 'salma_down']] = bta.smooth_and_lazy_moving_average(df['close'])

    # Method 2: Inspect one output
    result = bta.smooth_and_lazy_moving_average(df['close'])
    feature = result['salma_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.smooth_and_lazy_moving_average(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smooth_and_lazy_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['salma_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(smooth_and_lazy_moving_average)


if __name__ == "__main__":
    test()
