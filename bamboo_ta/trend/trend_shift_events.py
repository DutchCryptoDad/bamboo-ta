"""Closed-candle Trend Shift Events calculation."""

import pandas as pd

from bamboo_ta._chart_windows import first, stable_position
from bamboo_ta._pine_series import cross_down, cross_up, mean, since
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trend_shift_events(
    close: pd.Series,
    volume: pd.Series,
    memory: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require recent Stochastic RSI (RSI spans up to 1e-9 are flat), RSI and volume confirmations and emit only the first matching candle."""
    positive(memory=memory)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    value = rsi(close, 15)
    quick = mean(100 * stable_position(value, 15), 3)
    slow = mean(quick, 3)
    active = since(volume > mean(volume, 20)) <= memory
    rise = (
        (since(cross_up(quick - slow)) <= memory)
        & (since(cross_up(value - 20)) <= memory)
        & (since(cross_up(quick - 20) | cross_up(slow - 20)) <= memory)
    )
    fall = (
        (since(cross_down(quick - slow)) <= memory)
        & (since(cross_down(value - 80)) <= memory)
        & (since(cross_down(quick - 80) | cross_down(slow - 80)) <= memory)
    )
    bull = first(active & rise)
    bear = first(active & fall)
    result = pd.DataFrame(
        {"tse_bull": bull.astype(int), "tse_bear": bear.astype(int)}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trend_shift_events.__doc__ = """
Name:
    Trend Shift Events

Description:
    Require recent Stochastic RSI (RSI spans up to 1e-9 are flat), RSI and volume
    confirmations and emit only the first matching candle.

Sources:
    TrendShift [MOT] by TheBigDaddyMax, Pine v5, revision 208259 (MPL-2.0).
    https://www.tradingview.com/script/ZNEPyhWv/

Formula:
    value = rsi(close, 15)
    quick = mean(100 * stable_position(value, 15), 3)
    slow = mean(quick, 3)
    active = since(volume > mean(volume, 20)) <= memory
    rise = (since(cross_up(quick - slow)) <= memory) & (since(cross_up(value - 20)) <= memory)
    & (since(cross_up(quick - 20) | cross_up(slow - 20)) <= memory)
    fall = (since(cross_down(quick - slow)) <= memory) & (since(cross_down(value - 80)) <=
    memory) & (since(cross_down(quick - 80) | cross_down(slow - 80)) <= memory)
    bull = first(active & rise)
    bear = first(active & fall)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: tse_bull=0, tse_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require recent Stochastic RSI (RSI spans up to 1e-9 are flat), RSI and volume
    confirmations and emit only the first matching candle. Read the current row before
    applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - memory (int): Memory in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tse_bull, tse_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tse_bull:
        Event flag for bull (1 when true, otherwise 0).
    tse_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tse_bull', 'tse_bear']] = bta.trend_shift_events(df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.trend_shift_events(memory=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_shift_events", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trend_shift_events)


if __name__ == "__main__":
    test()
