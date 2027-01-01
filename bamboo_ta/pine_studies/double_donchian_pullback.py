"""Double donchian pullback on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import full_high, full_low
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def double_donchian_pullback(
    high: pd.Series,
    low: pd.Series,
    inner: int = 100,
    outer: int = 300,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate inner Donchian touches from new outer extremes. An inner touch alone marks a pullback."""
    positive(inner=inner)
    positive(outer=outer)
    if outer <= inner:
        raise ValueError("Expected outer > inner")
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    top = full_high(high, inner)
    bottom = full_low(low, inner)
    ceiling = full_high(high, outer)
    floor = full_low(low, outer)
    buy = (low == bottom) & ~(low == floor)
    sell = (high == top) & ~(high == ceiling)
    new_high = high == ceiling
    new_low = low == floor
    table = pd.DataFrame(
        {
            "double_donchian_pullback_top": top,
            "double_donchian_pullback_bottom": bottom,
            "double_donchian_pullback_ceiling": ceiling,
            "double_donchian_pullback_floor": floor,
            "double_donchian_pullback_buy": buy.astype(int),
            "double_donchian_pullback_sell": sell.astype(int),
            "double_donchian_pullback_new_high": new_high.astype(int),
            "double_donchian_pullback_new_low": new_low.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


double_donchian_pullback.__doc__ = """
Name:
    Double Donchian Pullback

Description:
    Separate inner Donchian touches from new outer extremes. An inner touch alone marks
    a pullback.

Sources:
    Double Donchian Channels [CrossTrade] by CrossTradeTeam, Pine v6, revision 195456 (MPL-2.0).
    https://www.tradingview.com/script/OHlUWLjT/

Formula:
    top = full_high(high, inner)
    bottom = full_low(low, inner)
    ceiling = full_high(high, outer)
    floor = full_low(low, outer)
    buy = (low == bottom) & ~(low == floor)
    sell = (high == top) & ~(high == ceiling)
    new_high = high == ceiling
    new_low = low == floor

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    top=99, bottom=99, ceiling=299, floor=299.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Separate inner Donchian touches from new outer extremes. An inner touch alone marks
    a pullback.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - inner (int): Inner in bars. Positive integer. Default is 100.
    - outer (int): Outer in bars. Positive integer. Default is 300.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns double_donchian_pullback_top, double_donchian_pullback_bottom, double_donchian_pullback_ceiling, double_donchian_pullback_floor, double_donchian_pullback_buy, double_donchian_pullback_sell, double_donchian_pullback_new_high, double_donchian_pullback_new_low.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    double_donchian_pullback_top:
        Current value of full_high(high, inner).
    double_donchian_pullback_bottom:
        Current value of full_low(low, inner).
    double_donchian_pullback_ceiling:
        Current value of full_high(high, outer).
    double_donchian_pullback_floor:
        Current value of full_low(low, outer).
    double_donchian_pullback_buy:
        1 when true, otherwise 0. (low == bottom) & ~(low == floor).
    double_donchian_pullback_sell:
        1 when true, otherwise 0. (high == top) & ~(high == ceiling).
    double_donchian_pullback_new_high:
        1 when true, otherwise 0. high == ceiling.
    double_donchian_pullback_new_low:
        1 when true, otherwise 0. low == floor.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['double_donchian_pullback_top', 'double_donchian_pullback_bottom', 'double_donchian_pullback_ceiling', 'double_donchian_pullback_floor', 'double_donchian_pullback_buy', 'double_donchian_pullback_sell', 'double_donchian_pullback_new_high', 'double_donchian_pullback_new_low']] = bta.double_donchian_pullback(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.double_donchian_pullback(inner=101, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("double_donchian_pullback", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(double_donchian_pullback)


if __name__ == "__main__":
    test()
