"""Closed-candle Liquidity Pools calculations."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, pivot
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def liquidity_pools(
    high: pd.Series,
    low: pd.Series,
    depth: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect when price crosses the most recent confirmed swing liquidity levels."""
    positive(depth=depth)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    top = pivot(high, depth, depth).ffill()
    floor = -pivot(-low, depth, depth).ffill()
    values = top, floor, cross_up(high - top), cross_down(low - floor)
    result = pd.DataFrame(
        dict(zip(["lp_high", "lp_low", "lp_buy_side", "lp_sell_side"], values, strict=True)),
        index=high.index,
    )
    for label in ["lp_buy_side", "lp_sell_side"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


liquidity_pools.__doc__ = """
Name:
    Liquidity Pools

Description:
    Detect when price crosses the most recent confirmed swing liquidity levels.

Sources:
    Liquidity Pools by FX365_Thailand, Pine v5, revision 207032 (MPL-2.0).
    https://www.tradingview.com/script/YHQBWfXw/

Formula:
    Confirm the latest equal extreme after depth candles on both sides. Hold each side
    independently. Compare current and previous prices with their contemporaneous levels. The
    first possible pivot appears at index twice depth.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Confirmed swing high. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - depth (int): Pivot depth in bars. Default is 4.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lp_high, lp_low, lp_buy_side, lp_sell_side. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    lp_high:
        Confirmed swing high.
    lp_low:
        Confirmed swing low.
    lp_buy_side:
        High crosses the latest high.
    lp_sell_side:
        Low crosses the latest low.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lp_high', 'lp_low', 'lp_buy_side', 'lp_sell_side']] = bta.liquidity_pools(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.liquidity_pools(df['high'], df['low'])
    feature = result['lp_high']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.liquidity_pools(depth=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("liquidity_pools", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(liquidity_pools)


if __name__ == "__main__":
    test()
