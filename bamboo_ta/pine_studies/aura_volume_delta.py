"""Aura volume delta on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def aura_volume_delta(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    smooth: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Integrate candle-direction volume with two exponential filters. A doji contributes zero. Mark crossings on the matching side of zero."""
    positive(length=length)
    positive(smooth=smooth)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    delta = choose(close > open_, volume, choose(close < open_, -volume, 0))
    flow = seeded_ema(delta, length)
    signal = seeded_ema(flow, smooth)
    buy = cross_up(flow - signal) & (flow > 0)
    sell = cross_up(signal - flow) & (flow < 0)
    table = pd.DataFrame(
        {
            "aura_volume_delta_flow": flow,
            "aura_volume_delta_signal": signal,
            "aura_volume_delta_buy": buy.astype(int),
            "aura_volume_delta_sell": sell.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


aura_volume_delta.__doc__ = """
Name:
    Aura Volume Delta

Description:
    Integrate candle-direction volume with two exponential filters. A doji contributes
    zero. Mark crossings on the matching side of zero.

Sources:
    Aura Volume Delta Matrix [Pineify] by Pineify, Pine v6, revision 219812 (MPL-2.0).
    https://www.tradingview.com/script/jVJa2Ftb/

Formula:
    delta = choose(close > open_, volume, choose(close < open_, -volume, 0))
    flow = seeded_ema(delta, length)
    signal = seeded_ema(flow, smooth)
    buy = cross_up(flow - signal) & (flow > 0)
    sell = cross_up(signal - flow) & (flow < 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    flow=13, signal=21.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Integrate candle-direction volume with two exponential filters. A doji contributes
    zero. Mark crossings on the matching side of zero.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 9.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aura_volume_delta_flow, aura_volume_delta_signal, aura_volume_delta_buy, aura_volume_delta_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    aura_volume_delta_flow:
        Current value of seeded_ema(delta, length).
    aura_volume_delta_signal:
        Current value of seeded_ema(flow, smooth).
    aura_volume_delta_buy:
        1 when true, otherwise 0. cross_up(flow - signal) & (flow > 0).
    aura_volume_delta_sell:
        1 when true, otherwise 0. cross_up(signal - flow) & (flow < 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aura_volume_delta_flow', 'aura_volume_delta_signal', 'aura_volume_delta_buy', 'aura_volume_delta_sell']] = bta.aura_volume_delta(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.aura_volume_delta(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aura_volume_delta", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(aura_volume_delta)


if __name__ == "__main__":
    test()
