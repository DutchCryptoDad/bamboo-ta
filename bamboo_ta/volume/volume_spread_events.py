"""Closed-candle Volume Spread Events calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_spread_events(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare volume to a prior candle and classify quiet bodies and high-volume closes at range extremes."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    quiet = volume < volume.shift(length)
    no_demand = (close > open_) & quiet
    no_supply = (close < open_) & quiet
    strong = (close > open_) & (volume > volume.shift(length)) & (close == high)
    weak = (close < open_) & (volume > volume.shift(length)) & (close == low)
    result = pd.DataFrame(
        {
            "vse_no_demand": no_demand.astype(int),
            "vse_no_supply": no_supply.astype(int),
            "vse_strong": strong.astype(int),
            "vse_weak": weak.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_spread_events.__doc__ = """
Name:
    Volume Spread Events

Description:
    Compare volume to a prior candle and classify quiet bodies and high-volume closes at range
    extremes.

Sources:
    Volume Spread Analysis Candle Patterns by deepu0010, Pine v4, revision 1353 (MPL-2.0).
    https://www.tradingview.com/script/0Cl7mEzy/

Formula:
    quiet = volume < volume.shift(length)
    no_demand = (close > open_) & quiet
    no_supply = (close < open_) & quiet
    strong = (close > open_) & (volume > volume.shift(length)) & (close == high)
    weak = (close < open_) & (volume > volume.shift(length)) & (close == low)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vse_no_demand=0, vse_no_supply=0, vse_strong=0, vse_weak=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare volume to a prior candle and classify quiet bodies and high-volume closes at range
    extremes. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vse_no_demand, vse_no_supply, vse_strong, vse_weak.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vse_no_demand:
        Event flag for no demand (1 when true, otherwise 0).
    vse_no_supply:
        Event flag for no supply (1 when true, otherwise 0).
    vse_strong:
        Event flag for strong (1 when true, otherwise 0).
    vse_weak:
        Event flag for weak (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vse_no_demand', 'vse_no_supply', 'vse_strong', 'vse_weak']] = bta.volume_spread_events(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_spread_events(length=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_spread_events", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_spread_events)


if __name__ == "__main__":
    test()
