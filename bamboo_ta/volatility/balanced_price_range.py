"""Closed-candle Balanced Price Range calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def balanced_price_range(
    high: pd.Series,
    low: pd.Series,
    limit: int = 10,
    threshold: float = 0.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Find overlaps between recent opposing three-bar gaps and report their next-bar alerts."""
    positive(limit=limit)
    bounded(threshold, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    bull = low > high.shift(2)
    bear = high < low.shift(2)
    pos = pd.Series(np.arange(len(high)), index=high.index)

    def match(event, other, floor, top, prior_floor, prior_top):
        age = pos - pos.where(other).ffill()
        a = np.maximum(floor, prior_floor.where(other).ffill())
        b = np.minimum(top, prior_top.where(other).ffill())
        valid = event & (age <= limit) & (b - a >= threshold)
        return valid.shift(fill_value=False), a.where(valid).shift(), b.where(valid).shift()

    u, a, b = match(bull, bear, high.shift(2), low, high, low.shift(2))
    d, f, g = match(bear, bull, high, low.shift(2), high.shift(2), low)
    values = u, d, a.where(u, f), b.where(u, g)
    result = pd.DataFrame(
        dict(zip(["bpr_bull", "bpr_bear", "bpr_lower", "bpr_upper"], values, strict=True)),
        index=high.index,
    )
    for label in ["bpr_bull", "bpr_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


balanced_price_range.__doc__ = """
Name:
    Balanced Price Range

Description:
    Find overlaps between recent opposing three-bar gaps and report their next-bar alerts.

Sources:
    Balanced Price Range (BPR) by tradeforopp, Pine v5, revision 2874 (MPL-2.0).
    https://www.tradingview.com/script/856oabwc-Balanced-Price-Range-BPR/

Formula:
    Intersect the newest gap with the latest opposite gap within limit bars. Require at least
    threshold absolute overlap. With the optional clean-range filter off, emit the bounds only
    on the following bar as in the source alerts.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Bullish range alert. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - limit (int): Maximum event age in bars. Default is 10.
    - threshold (float): Non-negative signal boundary. Default is 0.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bpr_bull, bpr_bear, bpr_lower, bpr_upper. Empty input returns None.
    A prefix adds prefix_ before each column.

Column meaning + practical usage:
    bpr_bull:
        Bullish range alert.
    bpr_bear:
        Bearish range alert.
    bpr_lower:
        Intersection floor on alert.
    bpr_upper:
        Intersection ceiling on alert.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bpr_bull', 'bpr_bear', 'bpr_lower', 'bpr_upper']] = bta.balanced_price_range(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.balanced_price_range(df['high'], df['low'])
    feature = result['bpr_bull']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.balanced_price_range(limit=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("balanced_price_range", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(balanced_price_range)


if __name__ == "__main__":
    test()
