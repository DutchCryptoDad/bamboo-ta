"""Top bottom age on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, highest, lowest, since
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def top_bottom_age(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Count bars since overlapping prior-window lows and highs. Signal when their ages cross after both have been observed."""
    positive(length=length)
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
    bottom = since((low < lowest(lag(low), length)) & (low <= lowest(lag(low, length), length)))
    top = since((high > highest(lag(high), length)) & (high >= highest(lag(high, length), length)))
    buy = cross_up(bottom - top)
    sell = cross_up(top - bottom)
    table = pd.DataFrame(
        {
            "top_bottom_age_bottom": bottom,
            "top_bottom_age_top": top,
            "top_bottom_age_buy": buy.astype(int),
            "top_bottom_age_sell": sell.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


top_bottom_age.__doc__ = """
Name:
    Top Bottom Age

Description:
    Count bars since overlapping prior-window lows and highs. Signal when their ages
    cross after both have been observed.

Sources:
    Top Bottom Indicator by ceyhun, Pine v4, revision 209220 (MPL-2.0).
    https://www.tradingview.com/script/aAUge288/

Formula:
    bottom = since((low < lowest(lag(low), length)) & (low <= lowest(lag(low, length),
    length)))
    top = since((high > highest(lag(high), length)) & (high >= highest(lag(high,
    length), length)))
    buy = cross_up(bottom - top)
    sell = cross_up(top - bottom)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    bottom=35, top=73.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Count bars since overlapping prior-window lows and highs. Signal when their ages
    cross after both have been observed.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns top_bottom_age_bottom, top_bottom_age_top, top_bottom_age_buy, top_bottom_age_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    top_bottom_age_bottom:
        Current value of since((low < lowest(lag(low), length)) & (low <=
        lowest(lag(low, length), length))).
    top_bottom_age_top:
        Current value of since((high > highest(lag(high), length)) & (high >=
        highest(lag(high, length), length))).
    top_bottom_age_buy:
        1 when true, otherwise 0. cross_up(bottom - top).
    top_bottom_age_sell:
        1 when true, otherwise 0. cross_up(top - bottom).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['top_bottom_age_bottom', 'top_bottom_age_top', 'top_bottom_age_buy', 'top_bottom_age_sell']] = bta.top_bottom_age(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.top_bottom_age(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("top_bottom_age", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(top_bottom_age)


if __name__ == "__main__":
    test()
