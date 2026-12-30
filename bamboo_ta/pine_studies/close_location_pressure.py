"""Close location pressure on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def close_location_pressure(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Allocate volume by where the bar closes in its range. A flat bar contributes zero to both rolling sums."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    buy = choose(high != low, volume * ratio(close - low, high - low), 0)
    sell = choose(high != low, volume * ratio(high - close, high - low), 0)
    buyers = length * mean(buy, length)
    sellers = length * mean(sell, length)
    delta = buy - sell
    table = pd.DataFrame(
        {
            "close_location_pressure_buyers": buyers,
            "close_location_pressure_sellers": sellers,
            "close_location_pressure_delta": delta,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


close_location_pressure.__doc__ = """
Name:
    Close Location Pressure

Description:
    Allocate volume by where the bar closes in its range. A flat bar contributes zero to
    both rolling sums.

Sources:
    Buying and Selling Pressure by DinoTradez, Pine v5, revision 213658 (MPL-2.0).
    https://www.tradingview.com/script/e5HRV3ZL/

Formula:
    buy = choose(high != low, volume * ratio(close - low, high - low), 0)
    sell = choose(high != low, volume * ratio(high - close, high - low), 0)
    buyers = length * mean(buy, length)
    sellers = length * mean(sell, length)
    delta = buy - sell

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    buyers=9, sellers=9, delta=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Allocate volume by where the bar closes in its range. A flat bar contributes zero to
    both rolling sums.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 10.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns close_location_pressure_buyers, close_location_pressure_sellers, close_location_pressure_delta.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    close_location_pressure_buyers:
        Current value of length * mean(buy, length).
    close_location_pressure_sellers:
        Current value of length * mean(sell, length).
    close_location_pressure_delta:
        Current value of buy - sell.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['close_location_pressure_buyers', 'close_location_pressure_sellers', 'close_location_pressure_delta']] = bta.close_location_pressure(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.close_location_pressure(length=11, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("close_location_pressure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(close_location_pressure)


if __name__ == "__main__":
    test()
