"""Luminous volume flow on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def luminous_volume_flow(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    smooth: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine body direction with close location to classify volume, then detect reversal crossings against a simple signal line."""
    positive(length=length)
    positive(smooth=smooth)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    buyers = choose((rounded(close - low - (high - close), 9) > 0) | (close > open_), volume, 0)
    sellers = choose((rounded(close - low - (high - close), 9) < 0) | (close < open_), volume, 0)
    flow = seeded_ema(buyers - sellers, length)
    signal = mean(flow, smooth)
    buy = cross_up(flow - signal) & (flow < 0)
    sell = cross_up(signal - flow) & (flow > 0)
    table = pd.DataFrame(
        {
            "luminous_volume_flow_flow": flow,
            "luminous_volume_flow_signal": signal,
            "luminous_volume_flow_buy": buy.astype(int),
            "luminous_volume_flow_sell": sell.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


luminous_volume_flow.__doc__ = """
Name:
    Luminous Volume Flow

Description:
    Combine body direction with close location to classify volume, then detect reversal
    crossings against a simple signal line.

Sources:
    Luminous Volume Flow Oscillator [Pineify] by Pineify, Pine v6, revision 167885 (MPL-2.0).
    https://www.tradingview.com/script/0KflNXqI/

Formula:
    buyers = choose((rounded(close - low - (high - close), 9) > 0) | (close > open_),
    volume, 0)
    sellers = choose((rounded(close - low - (high - close), 9) < 0) | (close < open_),
    volume, 0)
    flow = seeded_ema(buyers - sellers, length)
    signal = mean(flow, smooth)
    buy = cross_up(flow - signal) & (flow < 0)
    sell = cross_up(signal - flow) & (flow > 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    flow=13, signal=21.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Combine body direction with close location to classify volume, then detect reversal
    crossings against a simple signal line.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 9.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns luminous_volume_flow_flow, luminous_volume_flow_signal, luminous_volume_flow_buy, luminous_volume_flow_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    luminous_volume_flow_flow:
        Current value of seeded_ema(buyers - sellers, length).
    luminous_volume_flow_signal:
        Current value of mean(flow, smooth).
    luminous_volume_flow_buy:
        1 when true, otherwise 0. cross_up(flow - signal) & (flow < 0).
    luminous_volume_flow_sell:
        1 when true, otherwise 0. cross_up(signal - flow) & (flow > 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['luminous_volume_flow_flow', 'luminous_volume_flow_signal', 'luminous_volume_flow_buy', 'luminous_volume_flow_sell']] = bta.luminous_volume_flow(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.luminous_volume_flow(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("luminous_volume_flow", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(luminous_volume_flow)


if __name__ == "__main__":
    test()
