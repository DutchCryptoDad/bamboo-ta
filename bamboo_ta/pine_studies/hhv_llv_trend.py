"""Hhv llv trend on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hhv_llv_trend(
    high: pd.Series,
    low: pd.Series,
    fast: int = 3,
    slow: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure whether short-horizon extremes still match longer-horizon extremes, retaining both pairs of boundaries."""
    positive(fast=fast)
    positive(slow=slow)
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
    upper = highest(high, fast)
    lower = lowest(low, fast)
    ceiling = highest(high, slow)
    floor = lowest(low, slow)
    recent_high = upper == ceiling
    recent_low = lower == floor
    table = pd.DataFrame(
        {
            "hhv_llv_trend_upper": upper,
            "hhv_llv_trend_lower": lower,
            "hhv_llv_trend_ceiling": ceiling,
            "hhv_llv_trend_floor": floor,
            "hhv_llv_trend_recent_high": recent_high.astype(int),
            "hhv_llv_trend_recent_low": recent_low.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


hhv_llv_trend.__doc__ = """
Name:
    Hhv Llv Trend

Description:
    Measure whether short-horizon extremes still match longer-horizon extremes,
    retaining both pairs of boundaries.

Sources:
    HHV & LLV based Trend by NumberGames, Pine v4, revision 3270 (MPL-2.0).
    https://www.tradingview.com/script/nZSDgGwU-HHV-LLV-based-Trend/

Formula:
    upper = highest(high, fast)
    lower = lowest(low, fast)
    ceiling = highest(high, slow)
    floor = lowest(low, slow)
    recent_high = upper == ceiling
    recent_low = lower == floor

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=0, lower=0, ceiling=0, floor=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure whether short-horizon extremes still match longer-horizon extremes,
    retaining both pairs of boundaries.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - fast (int): Fast in bars. Positive integer. Default is 3.
    - slow (int): Slow in bars. Positive integer. Default is 10.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hhv_llv_trend_upper, hhv_llv_trend_lower, hhv_llv_trend_ceiling, hhv_llv_trend_floor, hhv_llv_trend_recent_high, hhv_llv_trend_recent_low.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    hhv_llv_trend_upper:
        Current value of highest(high, fast).
    hhv_llv_trend_lower:
        Current value of lowest(low, fast).
    hhv_llv_trend_ceiling:
        Current value of highest(high, slow).
    hhv_llv_trend_floor:
        Current value of lowest(low, slow).
    hhv_llv_trend_recent_high:
        1 when true, otherwise 0. upper == ceiling.
    hhv_llv_trend_recent_low:
        1 when true, otherwise 0. lower == floor.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hhv_llv_trend_upper', 'hhv_llv_trend_lower', 'hhv_llv_trend_ceiling', 'hhv_llv_trend_floor', 'hhv_llv_trend_recent_high', 'hhv_llv_trend_recent_low']] = bta.hhv_llv_trend(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.hhv_llv_trend(fast=4, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hhv_llv_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hhv_llv_trend)


if __name__ == "__main__":
    test()
