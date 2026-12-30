"""Closed-candle Momentum Trail Oscillator calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import hull, ratio, weighted
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_trail_oscillator(
    close: pd.Series,
    length: int = 21,
    width: float = 12.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track normalized double-smoothed momentum with two adaptive weighted trails."""
    positive(length=length)
    bounded(width, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    if length < 3:
        raise ValueError("length must be at least three")
    d = hull(close, length // 3).diff()
    x = 100 * ratio(ema(ema(d, length), length), ema(ema(d.abs(), length), length))
    base = weighted(x, 2)
    band = hull(x.diff().abs(), 5) * width

    def trail(bound, sign):
        buf = []
        result = []
        prev = 0.0
        weights = np.arange(1.0, 16.0) / 120
        for level, price in zip(bound, x.shift()):
            buf.append(
                level
                if np.isfinite(level) and (sign * (level - prev) < 0 or sign * (price - prev) > 0)
                else prev
            )
            if len(buf) > 15:
                buf.pop(0)
            value = np.dot(buf, weights) if len(buf) == 15 else np.nan
            result.append(value)
            prev = value if np.isfinite(value) else 0.0
        return pd.Series(result, index=x.index)

    upper = trail(base + band, 1)
    lower = trail(base - band, -1)
    direction = 1
    states = []
    for price, a, b in zip(x, upper, lower):
        if direction < 0 and price > a:
            direction = 1
        elif direction > 0 and price < b:
            direction = -1
        states.append(direction)
    values = x, upper, lower, states, cross_down(x - 40), cross_up(x + 40)
    result = pd.DataFrame(
        dict(
            zip(
                ["mto_value", "mto_upper", "mto_lower", "mto_state", "mto_over", "mto_under"],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    for label in ["mto_state", "mto_over", "mto_under"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_trail_oscillator.__doc__ = """
Name:
    Momentum Trail Oscillator

Description:
    Track normalized double-smoothed momentum with two adaptive weighted trails.

Sources:
    Momentum Trail Oscillator [AlgoAlpha] by AlgoAlpha, Pine v6, revision 179465 (MPL-2.0).
    https://www.tradingview.com/script/ASMMKIgo-Momentum-Trail-Oscillator-AlgoAlpha/

Formula:
    Double smooth Hull price changes and absolute changes then divide and scale by one
    hundred. Use two-bar weighted momentum and a five-bar Hull range to update fifteen-bar
    weighted trails. Direction starts positive. Crosses use plus and minus forty.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Momentum score. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 21.
    - width (float): Non-negative distance multiplier. Default is 12.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mto_value, mto_upper, mto_lower, mto_state, mto_over, mto_under.
    Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    mto_value:
        Momentum score.
    mto_upper:
        Upper trail.
    mto_lower:
        Lower trail.
    mto_state:
        Direction after trail crossings.
    mto_over:
        Exit above forty region.
    mto_under:
        Exit below minus forty region.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mto_value', 'mto_upper', 'mto_lower', 'mto_state', 'mto_over', 'mto_under']] = bta.momentum_trail_oscillator(df['close'])

    # Method 2: Inspect one output
    result = bta.momentum_trail_oscillator(df['close'])
    feature = result['mto_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.momentum_trail_oscillator(length=23, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_trail_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_trail_oscillator)


if __name__ == "__main__":
    test()
