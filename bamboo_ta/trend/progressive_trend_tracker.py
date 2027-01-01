"""Closed-candle Progressive Trend Tracker calculations."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def progressive_trend_tracker(
    high: pd.Series,
    low: pd.Series,
    length: int = 2,
    fast: int = 5,
    slow: int = 5,
    span: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Build a channel from nested price extrema with a variable moving average."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    positive(span=span)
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
    from bamboo_ta._adaptive_channel import variable_mean

    x = highest(lowest(high, fast), slow)
    y = lowest(highest(low, fast), slow)
    values = (
        highest(variable_mean(x, length) - 2 * deviation(x, length), span),
        lowest(variable_mean(y, length) + 2 * deviation(y, length), span),
    )
    result = pd.DataFrame(dict(zip(["ptt_high", "ptt_low"], values, strict=True)), index=high.index)
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


progressive_trend_tracker.__doc__ = """
Name:
    Progressive Trend Tracker

Description:
    Build a channel from nested price extrema with a variable moving average.

Sources:
    Progressive Trend Tracker by KivancOzbilgic, Pine v5, revision 196655 (MPL-2.0).
    https://www.tradingview.com/script/PJs6WwKV/

Formula:
    Take the lowest high, then the highest of these lows. Mirror for lows. Apply the nine-
    change CMO variable average seeded at zero and two population deviations. Track the
    maximum lower and minimum upper bounds over available history.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Rolling maximum of the lower bound on high prices. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - length (int): Main lookback in bars. Default is 2.
    - fast (int): Short window. Default is 5.
    - slow (int): Long window. Default is 5.
    - span (int): Secondary lookback. Default is 10.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ptt_high, ptt_low. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    ptt_high:
        Rolling maximum of the lower bound on high prices.
    ptt_low:
        Rolling minimum of the upper bound on low prices.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ptt_high', 'ptt_low']] = bta.progressive_trend_tracker(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.progressive_trend_tracker(df['high'], df['low'])
    feature = result['ptt_high']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.progressive_trend_tracker(length=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("progressive_trend_tracker", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(progressive_trend_tracker)


if __name__ == "__main__":
    test()
