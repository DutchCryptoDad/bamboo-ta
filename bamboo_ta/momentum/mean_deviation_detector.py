"""Mean Deviation Detector for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def mean_deviation_detector(
    close: pd.Series,
    fast: int = 15,
    slow: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure percentage distance from a hybrid reference line."""
    positive(fast=fast, slow=slow)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Average a fast SMA and a slow EMA.
    basis = (mean(close, fast) + ema(close, slow)) / 2
    values = (ratio(close - basis, basis) * 100,)
    result = pd.DataFrame(dict(zip(["mdd_percent"], values, strict=True)), index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


mean_deviation_detector.__doc__ = """
Name:
    Mean Deviation Detector

Description:
    Measure percentage distance from a hybrid reference line.

Sources:
    Mean Deviation Detector by PropNotes, Pine v4, revision 210756 (MPL-2.0).
    https://www.tradingview.com/script/bW3vQ6jD-Mean-Deviation-Detector-Throw-Out-All-Other-Indicators/

Formula:
    Average a fast SMA and a slow EMA. Divide the displacement by that reference after the SMA
    window fills.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Signed percentage above or below the hybrid mean. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - fast (int): Fast lookback. Default is 15.
    - slow (int): Slow lookback. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mdd_percent. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    mdd_percent:
        Signed percentage above or below the hybrid mean.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mdd_percent']] = bta.mean_deviation_detector(df['close'])

    # Method 2: Inspect one output
    result = bta.mean_deviation_detector(df['close'])
    feature = result['mdd_percent']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.mean_deviation_detector(fast=17, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mean_deviation_detector", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mean_deviation_detector)


if __name__ == "__main__":
    test()
