"""Liquidity flow zones on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import top_level
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def liquidity_flow_zones(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    depth: int = 5,
    length: int = 14,
    multiplier: float = 0.2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require an ATR-buffered breach and a close back across the last confirmed pivot. The pivot becomes available only after depth right bars."""
    positive(depth=depth)
    positive(length=length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    top = top_level(high, depth)
    bottom = -top_level(-low, depth)
    width = chart_atr(high, low, close, length) * multiplier
    bear = (high > top + width) & (close < top)
    bull = (low < bottom - width) & (close > bottom)
    table = pd.DataFrame(
        {
            "liquidity_flow_zones_top": top,
            "liquidity_flow_zones_bottom": bottom,
            "liquidity_flow_zones_bull": bull.astype(int),
            "liquidity_flow_zones_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


liquidity_flow_zones.__doc__ = """
Name:
    Liquidity Flow Zones

Description:
    Require an ATR-buffered breach and a close back across the last confirmed pivot. The
    pivot becomes available only after depth right bars.

Sources:
    Liquidity Flow Zones (LFZ) by ReubenMiles, Pine v6, revision 174164 (MPL-2.0).
    https://www.tradingview.com/script/5n9CIJkC/

Formula:
    top = top_level(high, depth)
    bottom = -top_level(-low, depth)
    width = chart_atr(high, low, close, length) * multiplier
    bear = (high > top + width) & (close < top)
    bull = (low < bottom - width) & (close > bottom)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    top=14, bottom=21.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require an ATR-buffered breach and a close back across the last confirmed pivot. The
    pivot becomes available only after depth right bars.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - depth (int): Depth in bars. Positive integer. Default is 5.
    - length (int): Length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 0.2.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns liquidity_flow_zones_top, liquidity_flow_zones_bottom, liquidity_flow_zones_bull, liquidity_flow_zones_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    liquidity_flow_zones_top:
        Current value of top_level(high, depth).
    liquidity_flow_zones_bottom:
        Current value of -top_level(-low, depth).
    liquidity_flow_zones_bull:
        1 when true, otherwise 0. (low < bottom - width) & (close > bottom).
    liquidity_flow_zones_bear:
        1 when true, otherwise 0. (high > top + width) & (close < top).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['liquidity_flow_zones_top', 'liquidity_flow_zones_bottom', 'liquidity_flow_zones_bull', 'liquidity_flow_zones_bear']] = bta.liquidity_flow_zones(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.liquidity_flow_zones(depth=6, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("liquidity_flow_zones", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(liquidity_flow_zones)


if __name__ == "__main__":
    test()
