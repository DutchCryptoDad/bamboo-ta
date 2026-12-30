"""Closed-candle Adaptive Connors RSI calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rank, ratio, rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def adaptive_connors_rsi(
    close: pd.Series,
    length: int = 24,
    streak: int = 20,
    period: int = 75,
    span: int = 14,
    threshold: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Switch between two Connors RSI threshold pairs according to a trailing z-score."""
    positive(length=length)
    positive(streak=streak)
    positive(period=period)
    positive(span=span)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    d = close.diff()
    run = []
    last = 0
    for x in d:
        last = 0 if x == 0 else max(0, last) + 1 if x > 0 else min(0, last) - 1
        run.append(last)
    x = (
        rsi(close, length)
        + rsi(pd.Series(run, index=close.index, dtype=float), streak)
        + rank(ratio(d, close.shift()), period)
    ) / 3
    z = ratio(x - mean(x, span), x.rolling(span).std(ddof=0))
    trend = z.abs() > threshold
    values = x, z, trend, hold(x > np.where(trend, 65, 70), x < np.where(trend, 35, 30))
    result = pd.DataFrame(
        dict(zip(["acrsi_value", "acrsi_z", "acrsi_trending", "acrsi_state"], values, strict=True)),
        index=close.index,
    )
    for label in ["acrsi_trending", "acrsi_state"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


adaptive_connors_rsi.__doc__ = """
Name:
    Adaptive Connors RSI

Description:
    Switch between two Connors RSI threshold pairs according to a trailing z-score.

Sources:
    Z-Score Adaptive Connors RSI by MintLeafEdge, Pine v6, revision 232403 (MPL-2.0).
    https://www.tradingview.com/script/uQDqQk9Q-Z-Score-Adaptive-Connors-RSI/

Formula:
    Average close RSI, signed streak RSI and the percentage of prior returns no larger than
    the current one. Initialize the first streak at minus one as in the source. Use population
    deviation after span scores. Hold the last decision beyond 65 or below 35 in trending mode
    and 70 or 30 otherwise.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Composite RSI. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 24.
    - streak (int): Streak period. Default is 20.
    - period (int): Secondary window in bars. Default is 75.
    - span (int): Secondary lookback. Default is 14.
    - threshold (float): Non-negative signal boundary. Default is 1.5.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns acrsi_value, acrsi_z, acrsi_trending, acrsi_state. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    acrsi_value:
        Composite RSI.
    acrsi_z:
        Standardized score.
    acrsi_trending:
        Absolute z-score over threshold.
    acrsi_state:
        Held direction with zero before the first event.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['acrsi_value', 'acrsi_z', 'acrsi_trending', 'acrsi_state']] = bta.adaptive_connors_rsi(df['close'])

    # Method 2: Inspect one output
    result = bta.adaptive_connors_rsi(df['close'])
    feature = result['acrsi_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.adaptive_connors_rsi(length=26, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("adaptive_connors_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(adaptive_connors_rsi)


if __name__ == "__main__":
    test()
