"""Closed-candle Divergence Weighted Supertrend calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean, pivot
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def divergence_weighted_supertrend(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    depth: int = 2,
    factor: float = 3.0,
    sensitivity: float = 0.3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Reduce the ATR multiplier after confirmed candle-pressure divergence against the current trend."""
    positive(length=length)
    positive(depth=depth)
    bounded(factor, 0)
    bounded(sensitivity, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    bounded(sensitivity, 0, 1)
    body = close - open_
    avg = mean(body.abs(), 6)
    pressure = ema(mean(ratio(body, avg).where(avg != 0, 0.0), 6) * 50, 7)

    def divergence(z, p):
        pt = pivot(z, depth, depth)
        price = p.shift(depth).where(pt.notna())
        return (pt < pt.ffill().shift()) & (price > price.ffill().shift())

    bull = divergence(-pressure, -low)
    bear = divergence(pressure, high)
    unit = chart_atr(high, low, close, length)
    side = kind = 0
    age = 201
    a = b = np.nan
    rows = []
    for mid, c, amp, u, d in zip((high + low) / 2, close, unit, bull, bear):
        prior = side
        if side <= 0 and c > (b if np.isfinite(b) else mid):
            side = 1
        elif side >= 0 and c < (a if np.isfinite(a) else mid):
            side = -1
        if u or d:
            kind, age = (1 if u else -1), 0
        elif prior != side:
            kind, age = 0, 201
        else:
            age += 1
        k = factor * (1 - sensitivity) if age <= 200 and kind == -side and prior == side else factor
        x, y = mid - k * amp, mid + k * amp
        a = max(x, a) if side == 1 else x
        b = min(y, b) if side == -1 else y
        rows.append((a if side == 1 else b, side, k))
    line, states, scale = zip(*rows)
    values = line, states, bull, bear, scale
    result = pd.DataFrame(
        dict(
            zip(
                ["dwst_line", "dwst_state", "dwst_bull", "dwst_bear", "dwst_factor"],
                values,
                strict=True,
            )
        ),
        index=open_.index,
    )
    for label in ["dwst_state", "dwst_bull", "dwst_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


divergence_weighted_supertrend.__doc__ = """
Name:
    Divergence Weighted Supertrend

Description:
    Reduce the ATR multiplier after confirmed candle-pressure divergence against the current
    trend.

Sources:
    SuperTrend Weighted by Divergence by Uncle_the_shooter, Pine v6, revision 207273 (MPL-2.0).
    https://www.tradingview.com/script/YUBXfhpq-SuperTrend-Weighted-by-Divergence/

Formula:
    Normalize body changes by mean absolute body over six bars. Smooth their six-bar sum with
    EMA seven. Compare successive oscillator pivots to corresponding prices on confirmation.
    Tighten the ATR multiplier for up to 200 bars until a flip. Start with midpoint
    comparisons before the Wilder ATR seed.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Active stop. Compare consecutive valid observations.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 10.
    - depth (int): Pivot depth in bars. Default is 2.
    - factor (float): Non-negative scale factor. Default is 3.0.
    - sensitivity (float): Sensitivity period. Default is 0.3.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dwst_line, dwst_state, dwst_bull, dwst_bear, dwst_factor. Empty
    input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    dwst_line:
        Active stop.
    dwst_state:
        Current side.
    dwst_bull:
        Bullish divergence confirmed.
    dwst_bear:
        Bearish divergence confirmed.
    dwst_factor:
        Effective ATR multiplier.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dwst_line', 'dwst_state', 'dwst_bull', 'dwst_bear', 'dwst_factor']] = bta.divergence_weighted_supertrend(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.divergence_weighted_supertrend(df['open'], df['high'], df['low'], df['close'])
    feature = result['dwst_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.divergence_weighted_supertrend(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("divergence_weighted_supertrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(divergence_weighted_supertrend)


if __name__ == "__main__":
    test()
