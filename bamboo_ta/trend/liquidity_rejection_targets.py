"""Closed-candle Liquidity Rejection Targets calculation."""

import pandas as pd

from bamboo_ta._chart_windows import last_high
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def liquidity_rejection_targets(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    reward: int = 2,
    depth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compute per-candle distances to low and high stops and reward targets from close. Use targets only on the corresponding confirmed sweep. No trades are simulated."""
    positive(reward=reward, depth=depth)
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
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    buy = (low < floor) & (close > floor)
    sell = (high > peak) & (close < peak)
    long_risk = close - low
    short_risk = high - close
    long_target = close + reward * long_risk
    short_target = close - reward * short_risk
    result = pd.DataFrame(
        {
            "lrt_buy": buy.astype(int),
            "lrt_sell": sell.astype(int),
            "lrt_long_risk": long_risk,
            "lrt_short_risk": short_risk,
            "lrt_long_target": long_target,
            "lrt_short_target": short_target,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


liquidity_rejection_targets.__doc__ = """
Name:
    Liquidity Rejection Targets

Description:
    Compute per-candle distances to low and high stops and reward targets from close. Use
    targets only on the corresponding confirmed sweep. No trades are simulated.

Sources:
    Liquidity Rejection Auto Target by ReubenMiles, Pine v6, revision 226335 (MPL-2.0).
    https://www.tradingview.com/script/p5VYiUET/

Formula:
    peak = last_high(high, depth, depth)
    floor = -last_high(-low, depth, depth)
    buy = (low < floor) & (close > floor)
    sell = (high > peak) & (close < peak)
    long_risk = close - low
    short_risk = high - close
    long_target = close + reward * long_risk
    short_target = close - reward * short_risk

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: lrt_buy=0, lrt_sell=0, lrt_long_risk=0, lrt_short_risk=0, lrt_long_target=0, lrt_short_target=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compute per-candle distances to low and high stops and reward targets from close. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - reward (int): Target reward per unit of risk. Default is 2.
    - depth (int): Depth in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lrt_buy, lrt_sell, lrt_long_risk, lrt_short_risk, lrt_long_target, lrt_short_target.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lrt_buy:
        Event flag for buy (1 when true, otherwise 0).
    lrt_sell:
        Event flag for sell (1 when true, otherwise 0).
    lrt_long_risk:
        Value of long risk on the current candle.
    lrt_short_risk:
        Value of short risk on the current candle.
    lrt_long_target:
        Value of long target on the current candle.
    lrt_short_target:
        Value of short target on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lrt_buy', 'lrt_sell', 'lrt_long_risk', 'lrt_short_risk', 'lrt_long_target', 'lrt_short_target']] = bta.liquidity_rejection_targets(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.liquidity_rejection_targets(reward=3, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("liquidity_rejection_targets", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(liquidity_rejection_targets)


if __name__ == "__main__":
    test()
