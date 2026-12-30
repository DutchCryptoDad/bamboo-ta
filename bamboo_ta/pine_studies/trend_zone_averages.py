"""Trend zone averages on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trend_zone_averages(
    close: pd.Series,
    fast: int = 50,
    middle: int = 100,
    slow: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Test price and three ordered simple averages for trend alignment and entry into each zone."""
    positive(fast=fast)
    positive(middle=middle)
    positive(slow=slow)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    quick = mean(close, fast)
    basis = mean(close, middle)
    long_ma = mean(close, slow)
    bull = (quick > basis) & (basis > long_ma) & (close > quick)
    bear = (quick < basis) & (basis < long_ma) & (close < quick)
    bull_start = first(bull)
    bear_start = first(bear)
    table = pd.DataFrame(
        {
            "trend_zone_averages_quick": quick,
            "trend_zone_averages_basis": basis,
            "trend_zone_averages_long_ma": long_ma,
            "trend_zone_averages_bull": bull.astype(int),
            "trend_zone_averages_bear": bear.astype(int),
            "trend_zone_averages_bull_start": bull_start.astype(int),
            "trend_zone_averages_bear_start": bear_start.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


trend_zone_averages.__doc__ = """
Name:
    Trend Zone Averages

Description:
    Test price and three ordered simple averages for trend alignment and entry into each
    zone.

Sources:
    Trend Zone Moving Averages [Find Better Trades] by FindBetterTrades, Pine v5, revision 216874 (MPL-2.0).
    https://www.tradingview.com/script/grX4H4Fy/

Formula:
    quick = mean(close, fast)
    basis = mean(close, middle)
    long_ma = mean(close, slow)
    bull = (quick > basis) & (basis > long_ma) & (close > quick)
    bear = (quick < basis) & (basis < long_ma) & (close < quick)
    bull_start = first(bull)
    bear_start = first(bear)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=49, basis=99, long_ma=199.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Test price and three ordered simple averages for trend alignment and entry into each
    zone.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Positive integer. Default is 50.
    - middle (int): Middle in bars. Positive integer. Default is 100.
    - slow (int): Slow in bars. Positive integer. Default is 200.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trend_zone_averages_quick, trend_zone_averages_basis, trend_zone_averages_long_ma, trend_zone_averages_bull, trend_zone_averages_bear, trend_zone_averages_bull_start, trend_zone_averages_bear_start.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    trend_zone_averages_quick:
        Current value of mean(close, fast).
    trend_zone_averages_basis:
        Current value of mean(close, middle).
    trend_zone_averages_long_ma:
        Current value of mean(close, slow).
    trend_zone_averages_bull:
        1 when true, otherwise 0. (quick > basis) & (basis > long_ma) & (close >
        quick).
    trend_zone_averages_bear:
        1 when true, otherwise 0. (quick < basis) & (basis < long_ma) & (close <
        quick).
    trend_zone_averages_bull_start:
        1 when true, otherwise 0. first(bull).
    trend_zone_averages_bear_start:
        1 when true, otherwise 0. first(bear).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trend_zone_averages_quick', 'trend_zone_averages_basis', 'trend_zone_averages_long_ma', 'trend_zone_averages_bull', 'trend_zone_averages_bear', 'trend_zone_averages_bull_start', 'trend_zone_averages_bear_start']] = bta.trend_zone_averages(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.trend_zone_averages(fast=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_zone_averages", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trend_zone_averages)


if __name__ == "__main__":
    test()
