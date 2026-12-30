"""Closed-candle Twin Range Filter calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema, hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def twin_range_filter(
    close: pd.Series,
    fast: int = 27,
    slow: int = 55,
    fast_factor: float = 1.6,
    slow_factor: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track a pair of exponential range estimates and flag alternating directional breaks."""
    positive(fast=fast)
    positive(slow=slow)
    bounded(fast_factor, 0)
    bounded(slow_factor, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    def span(n, f):
        return ema(ema(close.diff().abs(), n), 2 * n - 1) * f

    width = (span(fast, fast_factor) + span(slow, slow_factor)) / 2
    last = 0.0
    track = []
    for x, w in zip(close, width):
        last = min(max(last, x - w), x + w) if np.isfinite(w) else np.nan
        track.append(last)
        if np.isnan(last):
            last = 0.0
    line = pd.Series(track, index=close.index)
    move = hold(line.diff() > 0, line.diff() < 0)
    bias = hold(
        (close > line) & (move > 0) & (close.diff().abs() > 0),
        (close < line) & (move < 0) & (close.diff().abs() > 0),
    )
    values = line, (bias > 0) & (bias.shift() < 0), (bias < 0) & (bias.shift() > 0)
    result = pd.DataFrame(
        dict(zip(["trf_line", "trf_long", "trf_short"], values, strict=True)), index=close.index
    )
    for label in ["trf_long", "trf_short"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


twin_range_filter.__doc__ = """
Name:
    Twin Range Filter

Description:
    Track a pair of exponential range estimates and flag alternating directional breaks.

Sources:
    Twin Range Filter by colinmck, Pine v4, revision 228554 (MPL-2.0).
    https://www.tradingview.com/script/r2aZvj57-Twin-Range-Filter/

Formula:
    Double smooth absolute changes over n and 2n-1 bars for each window. Average the scaled
    ranges and clamp the previous line inside close plus or minus that width from bar two.
    Require a prior opposite bias.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Trailing range filter. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - fast (int): Short window. Default is 27.
    - slow (int): Long window. Default is 55.
    - fast_factor (float): Fast factor period. Default is 1.6.
    - slow_factor (float): Slow factor period. Default is 2.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trf_line, trf_long, trf_short. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    trf_line:
        Trailing range filter.
    trf_long:
        Switch into upward movement.
    trf_short:
        Switch into downward movement.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trf_line', 'trf_long', 'trf_short']] = bta.twin_range_filter(df['close'])

    # Method 2: Inspect one output
    result = bta.twin_range_filter(df['close'])
    feature = result['trf_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.twin_range_filter(fast=29, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("twin_range_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(twin_range_filter)


if __name__ == "__main__":
    test()
