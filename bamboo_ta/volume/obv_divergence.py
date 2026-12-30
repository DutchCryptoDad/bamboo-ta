"""Closed-candle OBV Divergence calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import pivot
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def obv_divergence(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    depth: int = 4,
    span: int = 50,
    limit: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect regular OBV divergences between trend-filtered price pivots."""
    positive(depth=depth)
    positive(span=span)
    positive(limit=limit)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    flow = (np.sign(close.diff()).fillna(0) * volume).cumsum()
    trend = ema(close, span)

    def event(price, sign):
        x = pivot(price, depth, depth)
        ok = x.notna() & (sign * (close.shift(depth) - trend) > 0)
        y = flow.shift(depth) * sign
        pos = pd.Series(np.arange(len(close)), index=close.index)

        def prior(s):
            return s.where(ok).ffill().shift()

        return ok & (x > prior(x)) & (y < prior(y)) & (pos - prior(pos) < limit) & (depth < limit)

    values = flow, event(-low, -1), event(high, 1)
    result = pd.DataFrame(
        dict(zip(["obvd_value", "obvd_bull", "obvd_bear"], values, strict=True)), index=high.index
    )
    for label in ["obvd_bull", "obvd_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


obv_divergence.__doc__ = """
Name:
    OBV Divergence

Description:
    Detect regular OBV divergences between trend-filtered price pivots.

Sources:
    OBV Divergence Indicator [TradingFinder] On-Balance Vol Reversal by TradingFinder, Pine v6, revision 210964 (MPL-2.0).
    https://www.tradingview.com/script/bhcf52DH-OBV-Divergence-Indicator-TradingFinder-On-Balance-Vol-Reversal/

Formula:
    Sum signed volume changes from zero. Require pivot close above the current EMA for highs
    or below for lows. Compare consecutive eligible pivots within limit bars and emit each
    event on confirmation only.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Cumulative signed volume. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - depth (int): Pivot depth in bars. Default is 4.
    - span (int): Secondary lookback. Default is 50.
    - limit (int): Maximum event age in bars. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns obvd_value, obvd_bull, obvd_bear. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    obvd_value:
        Cumulative signed volume.
    obvd_bull:
        Lower low with higher OBV.
    obvd_bear:
        Higher high with lower OBV.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['obvd_value', 'obvd_bull', 'obvd_bear']] = bta.obv_divergence(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.obv_divergence(df['high'], df['low'], df['close'], df['volume'])
    feature = result['obvd_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.obv_divergence(depth=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("obv_divergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(obv_divergence)


if __name__ == "__main__":
    test()
