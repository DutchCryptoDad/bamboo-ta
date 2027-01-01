"""Closed-candle Redk Auto Stepping Ladder calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, highest, lowest
from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def redk_auto_stepping_ladder(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    period: int = 20,
    width: float = 1.25,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare a daily auto-stepped Donchian midpoint with a weighted price wave."""
    positive(length=length)
    positive(period=period)
    bounded(width, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    price = (high + low + close) / 3
    levels = [2, 5, 10, 30, 100, 300, 500, 1000, 2000, 5000, 10000, 20000, 50000]
    steps = np.array(
        [0.01, 0.02, 0.1, 0.2, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 500.0, 1000.0]
    )
    step = steps[np.searchsorted(levels, price, side="right")]
    mid = (highest(high, length) + lowest(low, length)) / 2
    line = (np.floor(mid / step + 0.5) * step).where(price > 0.01, mid)
    weights = (2 * 500**0.25 - 1) ** np.arange(5.0)
    signal = weighted(price.rolling(5).apply(lambda x: np.average(x, weights=weights), raw=True), 3)
    changed = line.diff().abs() > 0
    band = (width * chart_atr(high, low, close, period)).where(changed).ffill()
    values = (
        line,
        signal,
        line + band,
        line - band,
        cross_up(signal - line),
        cross_down(signal - line),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["ras_line", "ras_signal", "ras_upper", "ras_lower", "ras_up", "ras_down"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["ras_up", "ras_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


redk_auto_stepping_ladder.__doc__ = """
Name:
    Redk Auto Stepping Ladder

Description:
    Compare a daily auto-stepped Donchian midpoint with a weighted price wave.

Sources:
    RedK Auto-Stepping Ladder Trader by RedKTrader, Pine v5, revision 5205 (MPL-2.0).
    https://www.tradingview.com/script/jja8TYjc-RedK-Auto-Stepping-Ladder-Trader/

Formula:
    Round the available Donchian midpoint using the source daily price tiers. Smooth typical
    price with five exponential weights and a three-bar weighted average. Freeze Wilder ATR
    width on ladder changes only. Use daily candles for the source configuration.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Daily ladder. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 10.
    - period (int): Secondary window in bars. Default is 20.
    - width (float): Non-negative distance multiplier. Default is 1.25.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ras_line, ras_signal, ras_upper, ras_lower, ras_up, ras_down. Empty
    input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    ras_line:
        Daily ladder.
    ras_signal:
        CoRa signal.
    ras_upper:
        Frozen upper envelope.
    ras_lower:
        Frozen lower envelope.
    ras_up:
        Signal crosses above ladder.
    ras_down:
        Signal crosses below ladder.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ras_line', 'ras_signal', 'ras_upper', 'ras_lower', 'ras_up', 'ras_down']] = bta.redk_auto_stepping_ladder(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.redk_auto_stepping_ladder(df['high'], df['low'], df['close'])
    feature = result['ras_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.redk_auto_stepping_ladder(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("redk_auto_stepping_ladder", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(redk_auto_stepping_ladder)


if __name__ == "__main__":
    test()
