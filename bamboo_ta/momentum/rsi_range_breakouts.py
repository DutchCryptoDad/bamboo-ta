"""Closed-candle RSI Range Breakouts calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_range_breakouts(
    close: pd.Series,
    length: int = 14,
    span: int = 200,
    width: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify RSI breakout bars using a price-dependent center."""
    positive(length=length)
    positive(span=span)
    bounded(width, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    center = pd.Series(np.where(close > mean(close, span), 55.0, 45.0), index=close.index)
    delta = rsi(close, length) - center
    active = delta.abs() <= width
    values = center, active, delta > width, delta < -width, active.shift(fill_value=False) & ~active
    result = pd.DataFrame(
        dict(
            zip(["rrb_center", "rrb_range", "rrb_up", "rrb_down", "rrb_end"], values, strict=True)
        ),
        index=close.index,
    )
    for label in ["rrb_range", "rrb_up", "rrb_down", "rrb_end"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_range_breakouts.__doc__ = """
Name:
    RSI Range Breakouts

Description:
    Classify RSI breakout bars using a price-dependent center.

Sources:
    RSI Support & Resistance Breakouts with Orderblocks by CoffeeshopCrypto, Pine v6, revision 193962 (MPL-2.0).
    https://www.tradingview.com/script/Mz1GF2YH-RSI-Support-Resistance-Breakouts-with-Orderblocks/

Formula:
    Use 55 when price exceeds its full SMA and 45 otherwise. Classify RSI outside center plus
    or minus width from its first valid Wilder seed. Report the first bar outside each range.
    This covers the source breakout colors and box-end event without rendering order blocks.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Active RSI midpoint. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 14.
    - span (int): Secondary lookback. Default is 200.
    - width (float): Non-negative distance multiplier. Default is 2.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rrb_center, rrb_range, rrb_up, rrb_down, rrb_end. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    rrb_center:
        Active RSI midpoint.
    rrb_range:
        Within the neutral interval.
    rrb_up:
        Above the upper boundary.
    rrb_down:
        Below the lower boundary.
    rrb_end:
        Closed neutral range.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rrb_center', 'rrb_range', 'rrb_up', 'rrb_down', 'rrb_end']] = bta.rsi_range_breakouts(df['close'])

    # Method 2: Inspect one output
    result = bta.rsi_range_breakouts(df['close'])
    feature = result['rrb_center']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rsi_range_breakouts(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_range_breakouts", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_range_breakouts)


if __name__ == "__main__":
    test()
