"""Closed-candle Stochastic Candles calculations."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stochastic_candles(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    step: int = 10,
    windows: int = 28,
    smooth: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Aggregate stochastic momentum across a ladder of time horizons."""
    positive(step=step)
    positive(windows=windows)
    positive(smooth=smooth)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    if windows > 28:
        raise ValueError("windows must not exceed 28")

    def component(n):
        base = low.rolling(n).min()
        return ema(ratio(100 * (close - base), high.rolling(n).max() - base), smooth)

    values = (sum(component(i * step) for i in range(1, windows + 1)) / windows,)
    result = pd.DataFrame(dict(zip(["stc_average"], values, strict=True)), index=high.index)
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


stochastic_candles.__doc__ = """
Name:
    Stochastic Candles

Description:
    Aggregate stochastic momentum across a ladder of time horizons.

Sources:
    Stochastic Candles by Violent, Pine v4, revision 206035 (MPL-2.0).
    https://www.tradingview.com/script/XPkVmxV8-Stochastic-Candles/

Formula:
    Average the EMA of stochastic close position over step times each integer from one through
    windows. The chart color is omitted. Require a complete price window at every horizon and
    a nonzero range.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Mean smoothed stochastic used for the candle color. Compare consecutive valid
    observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - step (int): Window increment. Default is 10.
    - windows (int): Windows period. Default is 28.
    - smooth (int): Smoothing window. Default is 2.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns stc_average. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    stc_average:
        Mean smoothed stochastic used for the candle color.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['stc_average']] = bta.stochastic_candles(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.stochastic_candles(df['high'], df['low'], df['close'])
    feature = result['stc_average']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.stochastic_candles(step=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stochastic_candles)


if __name__ == "__main__":
    test()
