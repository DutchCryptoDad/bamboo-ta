"""Webby year distance on closed candles."""

import pandas as pd
from numpy import maximum

from bamboo_ta._pine_series import highest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def webby_year_distance(
    high: pd.Series,
    close: pd.Series,
    length: int = 251,
    floor_pct: float = 25.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure percentage distance from the rolling high. The displayed value is floored at minus twenty-five percent while the raw series is retained."""
    positive(length=length)
    bounded(floor_pct, 0, 100)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            close,
        )
    ):
        return None
    high = high.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(high, length)
    distance = 100 * ratio(close - peak, peak)
    display = maximum(distance, -floor_pct)
    table = pd.DataFrame(
        {
            "webby_year_distance_peak": peak,
            "webby_year_distance_distance": distance,
            "webby_year_distance_display": display,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


webby_year_distance.__doc__ = """
Name:
    Webby Year Distance

Description:
    Measure percentage distance from the rolling high. The displayed value is floored at
    minus twenty-five percent while the raw series is retained.

Sources:
    Webby % Off 52 Week by Amphibiantrading, Pine v5, revision 1208 (MPL-2.0).
    https://www.tradingview.com/script/i03UcrD5-Webby-Off-52-Week/

Formula:
    peak = highest(high, length)
    distance = 100 * ratio(close - peak, peak)
    display = maximum(distance, -floor_pct)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=0, distance=0, display=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure percentage distance from the rolling high. The displayed value is floored at
    minus twenty-five percent while the raw series is retained.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 251.
    - floor_pct (float): Floor percentage in the interval [0, 100]. Default is 25.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns webby_year_distance_peak, webby_year_distance_distance, webby_year_distance_display.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    webby_year_distance_peak:
        Current value of highest(high, length).
    webby_year_distance_distance:
        Current value of 100 * ratio(close - peak, peak).
    webby_year_distance_display:
        Current value of maximum(distance, -floor_pct).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['webby_year_distance_peak', 'webby_year_distance_distance', 'webby_year_distance_display']] = bta.webby_year_distance(df['high'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.webby_year_distance(length=252, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("webby_year_distance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(webby_year_distance)


if __name__ == "__main__":
    test()
