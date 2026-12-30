"""Closed-candle Bollinger OTT Spread calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bollinger_ott_spread(
    close: pd.Series,
    length: int = 2,
    period: int = 2,
    percent: float = 10.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track independent optimized trend trackers on both sides of an adaptive volatility channel."""
    positive(length=length)
    positive(period=period)
    bounded(percent, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    from bamboo_ta._adaptive_channel import variable_mean

    basis = variable_mean(close, length)
    dev = 2 * deviation(close, length)

    def tracker(x):
        direction = 1
        lower = upper = np.nan
        result = []
        for v in variable_mean(x, period):
            a, b = v * (1 - percent / 100), v * (1 + percent / 100)
            if direction < 0 and v > upper:
                direction = 1
            elif direction > 0 and v < lower:
                direction = -1
            lower = max(a, lower) if v > lower else a
            upper = min(b, upper) if v < upper else b
            stop = lower if direction == 1 else upper
            result.append(stop * (1 + percent / 200 if v > stop else 1 - percent / 200))
        return pd.Series(result, index=close.index).shift(2)

    top = tracker(basis + dev)
    bottom = tracker(basis - dev)
    values = basis, top, bottom, top - bottom
    result = pd.DataFrame(
        dict(zip(["bots_basis", "bots_high", "bots_low", "bots_spread"], values, strict=True)),
        index=close.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bollinger_ott_spread.__doc__ = """
Name:
    Bollinger OTT Spread

Description:
    Track independent optimized trend trackers on both sides of an adaptive volatility
    channel.

Sources:
    Bollinger OTT Spread by KivancOzbilgic, Pine v5, revision 218140 (MPL-2.0).
    https://www.tradingview.com/script/hynBgzIQ/

Formula:
    Use the variable average of close and two population deviations. Smooth each band with a
    second variable average. Trail percentage stops independently, switching direction through
    the prior stop. Delay both tracker values by two bars as plotted. The basis starts at
    zero.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Adaptive basis. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 2.
    - period (int): Secondary window in bars. Default is 2.
    - percent (float): Percent period. Default is 10.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bots_basis, bots_high, bots_low, bots_spread. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    bots_basis:
        Adaptive basis.
    bots_high:
        Delayed upper tracker.
    bots_low:
        Delayed lower tracker.
    bots_spread:
        Upper minus lower tracker.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bots_basis', 'bots_high', 'bots_low', 'bots_spread']] = bta.bollinger_ott_spread(df['close'])

    # Method 2: Inspect one output
    result = bta.bollinger_ott_spread(df['close'])
    feature = result['bots_basis']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.bollinger_ott_spread(length=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bollinger_ott_spread", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bollinger_ott_spread)


if __name__ == "__main__":
    test()
