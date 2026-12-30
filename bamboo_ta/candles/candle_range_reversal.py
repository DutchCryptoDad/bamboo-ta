"""Closed-candle Candle Range Reversal calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_range_reversal(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    lag_bars: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a failed extension through a prior directional candle followed by a close through its settlement."""
    positive(lag_bars=lag_bars)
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
    bull = (
        (close.shift(lag_bars) < open_.shift(lag_bars))
        & (low < low.shift(lag_bars))
        & (close > close.shift(lag_bars))
    )
    bear = (
        (close.shift(lag_bars) > open_.shift(lag_bars))
        & (high > high.shift(lag_bars))
        & (close < close.shift(lag_bars))
    )
    result = pd.DataFrame(
        {"crr_bull": bull.astype(int), "crr_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


candle_range_reversal.__doc__ = """
Name:
    Candle Range Reversal

Description:
    Require a failed extension through a prior directional candle followed by a close through
    its settlement.

Sources:
    Candle Range Theory (CRT) indicator by Giancarlo_Adorno, Pine v5, revision 169368 (MPL-2.0).
    https://www.tradingview.com/script/1crkWsvy/

Formula:
    bull = (close.shift(lag_bars) < open_.shift(lag_bars)) & (low < low.shift(lag_bars)) &
    (close > close.shift(lag_bars))
    bear = (close.shift(lag_bars) > open_.shift(lag_bars)) & (high > high.shift(lag_bars)) &
    (close < close.shift(lag_bars))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: crr_bull=0, crr_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require a failed extension through a prior directional candle followed by a close through
    its settlement. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lag_bars (int): Lag bars in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns crr_bull, crr_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    crr_bull:
        Event flag for bull (1 when true, otherwise 0).
    crr_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['crr_bull', 'crr_bear']] = bta.candle_range_reversal(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.candle_range_reversal(lag_bars=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_range_reversal", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_range_reversal)


if __name__ == "__main__":
    test()
