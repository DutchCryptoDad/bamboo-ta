"""Closed-bar calculation for archive study 34824."""

import pandas as pd

from bamboo_ta._pine_stats import ratio, weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def supply_demand_volume(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    smoothing: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate supply demand volume."""
    positive(length=length, smoothing=smoothing)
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

    # Allocate volume by candle direction and wick fraction then apply two WMAs.
    span = high - low
    wick = span - (close - open_).abs()
    bull = volume * ratio(span.where(close >= open_, wick), span + wick).where(span > 0, 0.5)
    sd_demand = weighted(weighted(bull, length), smoothing)
    sd_supply = weighted(weighted(volume - bull, length), smoothing)
    sd_net = sd_demand - sd_supply
    result = pd.DataFrame(
        {
            "sd_demand": sd_demand,
            "sd_supply": sd_supply,
            "sd_net": sd_net,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


supply_demand_volume.__doc__ = """
Name:
    Supply Demand Volume

Description:
    Closed-bar outputs for RedK_Supply/Demand Volume Viewer v3.0.
    First finite candle on the reference path (one-based):
    sd_demand=12, sd_supply=12, sd_net=12.

Sources:
    RedKTrader - May 14 2021, Pine Script v5, archive 34824, revision 65517.
    https://github.com/regalouisei/collect-tradingview/blob/246585fa868efd79b3c8b8d56a9b7b5e19851742/pinescript/editors_picks/redk-supplydemand-volume-viewer-v1.pine

Formula:
    Allocate volume by candle direction and wick fraction then apply two WMAs.

Availability:
    Leading missing rows on the default reference input: 11
    (sd_demand, sd_supply, sd_net). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read sd_demand alongside sd_supply on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sd_demand, sd_supply, sd_net.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sd_demand:
        Calculation in local variables: weighted(weighted(bull, length), smoothing)
    sd_supply:
        Calculation in local variables: weighted(weighted(volume - bull, length), smoothing)
    sd_net:
        Calculation in local variables: sd_demand - sd_supply

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sd_demand', 'sd_supply', 'sd_net']
    df[columns] = bta.supply_demand_volume(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.supply_demand_volume(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.supply_demand_volume(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['sd_demand']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("supply_demand_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(supply_demand_volume)


if __name__ == "__main__":
    test()
