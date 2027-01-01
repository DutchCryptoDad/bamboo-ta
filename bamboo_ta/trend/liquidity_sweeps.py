"""Closed-candle Liquidity Sweeps calculation."""

import pandas as pd

from bamboo_ta._chart_windows import last_high
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def liquidity_sweeps(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    left: int = 5,
    right: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect intrabar breaches that close back inside the last confirmed swing levels. Wait right bars for each pivot."""
    positive(left=left, right=right)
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
    peak = last_high(high, left, right)
    floor = -last_high(-low, left, right)
    bull = (low < floor) & (close > floor)
    bear = (high > peak) & (close < peak)
    result = pd.DataFrame(
        {
            "sweep_peak": peak,
            "sweep_floor": floor,
            "sweep_bull": bull.astype(int),
            "sweep_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


liquidity_sweeps.__doc__ = """
Name:
    Liquidity Sweeps

Description:
    Detect intrabar breaches that close back inside the last confirmed swing levels. Wait
    right bars for each pivot.

Sources:
    ICT Liquidity Sweeps Swing High/Low [JPT] by Jos-ProTrader, Pine v6, revision 210477 (MPL-2.0).
    https://www.tradingview.com/script/bIXnbE5a/

Formula:
    peak = last_high(high, left, right)
    floor = -last_high(-low, left, right)
    bull = (low < floor) & (close > floor)
    bear = (high > peak) & (close < peak)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: sweep_peak=14, sweep_floor=29, sweep_bull=0, sweep_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Detect intrabar breaches that close back inside the last confirmed swing levels. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - left (int): Left in bars. Default is 5.
    - right (int): Right in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sweep_peak, sweep_floor, sweep_bull, sweep_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sweep_peak:
        Value of peak on the current candle.
    sweep_floor:
        Value of floor on the current candle.
    sweep_bull:
        Event flag for bull (1 when true, otherwise 0).
    sweep_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sweep_peak', 'sweep_floor', 'sweep_bull', 'sweep_bear']] = bta.liquidity_sweeps(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.liquidity_sweeps(left=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("liquidity_sweeps", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(liquidity_sweeps)


if __name__ == "__main__":
    test()
