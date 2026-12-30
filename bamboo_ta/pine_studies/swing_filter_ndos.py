"""Swing filter ndos on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def swing_filter_ndos(
    close: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Average the distance from the high to the lagged close and the distance from the low to the current close as a percentage of range."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(close, length)
    floor = lowest(close, length)
    score = 50 * ratio(peak - lag(close, length) + close - floor, peak - floor)
    table = pd.DataFrame({"swing_filter_ndos_score": score}, index=close.index)
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


swing_filter_ndos.__doc__ = """
Name:
    Swing Filter Ndos

Description:
    Average the distance from the high to the lagged close and the distance from the low
    to the current close as a percentage of range.

Sources:
    [LunaOwl] Swing Filter by LunaOwl, Pine v4, revision 188683 (MPL-2.0).
    https://www.tradingview.com/script/IT1lt7pl/

Formula:
    peak = highest(close, length)
    floor = lowest(close, length)
    score = 50 * ratio(peak - lag(close, length) + close - floor, peak - floor)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    score=100.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Average the distance from the high to the lagged close and the distance from the low
    to the current close as a percentage of range.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 100.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns swing_filter_ndos_score.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    swing_filter_ndos_score:
        Current value of 50 * ratio(peak - lag(close, length) + close - floor, peak
        - floor).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['swing_filter_ndos_score']] = bta.swing_filter_ndos(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.swing_filter_ndos(length=101, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_filter_ndos", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(swing_filter_ndos)


if __name__ == "__main__":
    test()
