"""Volatility Adjusted EWMA for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta._trailing import hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_adjusted_ewma(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 25,
    atr_length: int = 14,
    smooth: int = 5,
    factor: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Slow the moving average when ATR rises relative to price."""
    positive(length=length, atr_length=atr_length, smooth=smooth)
    bounded(factor, 0)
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
    # Effective span is length times (1 + factor times ATR / close).
    alpha = 2 / (1 + length * (1 + factor * ratio(chart_atr(high, low, close, atr_length), close)))
    history = []
    previous = np.nan
    for price, gain in zip(close, alpha):
        previous = price if pd.isna(previous) else gain * price + (1 - gain) * previous
        history.append(previous)
    line = mean(pd.Series(history, index=close.index), smooth)
    values = line, hold(line.diff() > 0, line.diff() < 0)
    result = pd.DataFrame(
        dict(zip(["vaewma_value", "vaewma_direction"], values, strict=True)), index=high.index
    )
    for label in ["vaewma_direction"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_adjusted_ewma.__doc__ = """
Name:
    Volatility Adjusted EWMA

Description:
    Slow the moving average when ATR rises relative to price.

Sources:
    TS Volatility-Adjusted EWMA by TobbySimard, Pine v5, revision 175824 (MPL-2.0).
    https://www.tradingview.com/script/7Ew6jdFI-TS-Volatility-Adjusted-EWMA/

Formula:
    Effective span is length times (1 + factor times ATR / close). Seed from price whenever
    the previous estimate is missing, including during ATR startup. Smooth with a trailing
    SMA.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Smoothed adaptive average. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 25.
    - atr_length (int): Wilder ATR period. Default is 14.
    - smooth (int): Smoothing period. Default is 5.
    - factor (float): Adjustment coefficient. Default is 1.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vaewma_value, vaewma_direction. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    vaewma_value:
        Smoothed adaptive average.
    vaewma_direction:
        Last nonzero slope sign, initially zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vaewma_value', 'vaewma_direction']] = bta.volatility_adjusted_ewma(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.volatility_adjusted_ewma(df['high'], df['low'], df['close'])
    feature = result['vaewma_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.volatility_adjusted_ewma(length=27, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_adjusted_ewma", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['vaewma_direction'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_adjusted_ewma)


if __name__ == "__main__":
    test()
