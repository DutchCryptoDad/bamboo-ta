"""Median MACD for closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def median_macd(
    close: pd.Series,
    length: int = 11,
    fast: int = 6,
    slow: int = 36,
    signal: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Reduce sensitivity to individual spikes before measuring momentum."""
    positive(length=length, fast=fast, slow=slow, signal=signal)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Take the lower median of each complete close window.
    middle = close.rolling(length).quantile(0.5, interpolation="lower")
    line = ema(middle, fast) - ema(middle, slow)
    trigger = ema(line, signal)
    values = line, trigger, line - trigger
    result = pd.DataFrame(
        dict(zip(["mmed_line", "mmed_signal", "mmed_delta"], values, strict=True)),
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


median_macd.__doc__ = """
Name:
    Median MACD

Description:
    Reduce sensitivity to individual spikes before measuring momentum.

Sources:
    Median MACD - Mattes by Mattes00, Pine v6, revision 218916 (MPL-2.0).
    https://www.tradingview.com/script/iiddBTuE-Median-MACD-Mattes/

Formula:
    Take the lower median of each complete close window. Apply MACD to this series. The first
    median seeds both EMAs.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Median-based MACD. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 11.
    - fast (int): Fast lookback. Default is 6.
    - slow (int): Slow lookback. Default is 36.
    - signal (int): Signal smoothing period. Default is 21.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mmed_line, mmed_signal, mmed_delta. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    mmed_line:
        Median-based MACD.
    mmed_signal:
        EMA of MACD.
    mmed_delta:
        Difference shown in the source histogram.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mmed_line', 'mmed_signal', 'mmed_delta']] = bta.median_macd(df['close'])

    # Method 2: Inspect one output
    result = bta.median_macd(df['close'])
    feature = result['mmed_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.median_macd(length=13, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("median_macd", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(median_macd)


if __name__ == "__main__":
    test()
