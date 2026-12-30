"""Closed-candle RSI Swing Indicator calculations."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_swing_indicator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 7,
    upper: float = 70.0,
    lower: float = 30.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Freeze RSI swing extremes only when the opposite zone is reached."""
    positive(length=length)
    bounded(upper, 0)
    bounded(lower, 0)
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
    if not lower < upper <= 100:
        raise ValueError("use ordered RSI bounds within 0 to 100")
    x = rsi(close, length)
    side = hold(x >= upper, x <= lower)
    legs = side.ne(side.shift()).cumsum()
    a = high.groupby(legs).cummax().shift()
    b = low.groupby(legs).cummin().shift()
    values = (
        x,
        side,
        a.where((side < 0) & (side.shift() > 0)),
        b.where((side > 0) & (side.shift() < 0)),
    )
    result = pd.DataFrame(
        dict(zip(["rsw_rsi", "rsw_state", "rsw_peak", "rsw_trough"], values, strict=True)),
        index=high.index,
    )
    for label in ["rsw_state"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_swing_indicator.__doc__ = """
Name:
    RSI Swing Indicator

Description:
    Freeze RSI swing extremes only when the opposite zone is reached.

Sources:
    RSI Swing Indicator by MrDinasty, Pine v4, revision 232248 (MPL-2.0).
    https://www.tradingview.com/script/uHew29m1-RSI-Swing-Indicator-v2/

Formula:
    Start a leg at the first overbought or oversold observation after Wilder RSI warms up.
    Keep improving the extreme through neutral candles. Publish the preceding leg on entry to
    the opposite zone without moving the label back.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Wilder RSI. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 7.
    - upper (float): Upper period. Default is 70.0.
    - lower (float): Lower period. Default is 30.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rsw_rsi, rsw_state, rsw_peak, rsw_trough. Empty input returns None.
    A prefix adds prefix_ before each column.

Column meaning + practical usage:
    rsw_rsi:
        Wilder RSI.
    rsw_state:
        Last extreme zone.
    rsw_peak:
        Completed swing high.
    rsw_trough:
        Completed swing low.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rsw_rsi', 'rsw_state', 'rsw_peak', 'rsw_trough']] = bta.rsi_swing_indicator(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.rsi_swing_indicator(df['high'], df['low'], df['close'])
    feature = result['rsw_rsi']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rsi_swing_indicator(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_swing_indicator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_swing_indicator)


if __name__ == "__main__":
    test()
