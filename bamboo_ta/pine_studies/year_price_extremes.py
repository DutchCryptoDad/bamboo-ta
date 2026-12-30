"""Year price extremes on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def year_price_extremes(
    high: pd.Series,
    low: pd.Series,
    length: int = 251,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track the rolling high, low and midpoint using 251 bars as the original daily year approximation."""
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
    peak = highest(high, length)
    floor = lowest(low, length)
    middle = (peak + floor) / 2
    table = pd.DataFrame(
        {
            "year_price_extremes_peak": peak,
            "year_price_extremes_floor": floor,
            "year_price_extremes_middle": middle,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


year_price_extremes.__doc__ = """
Name:
    Year Price Extremes

Description:
    Track the rolling high, low and midpoint using 251 bars as the original daily year
    approximation.

Sources:
    52 Week High Low by ceyhun, Pine v5, revision 237585 (MPL-2.0).
    https://www.tradingview.com/script/yzONWYUy/

Formula:
    peak = highest(high, length)
    floor = lowest(low, length)
    middle = (peak + floor) / 2

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=0, floor=0, middle=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Track the rolling high, low and midpoint using 251 bars as the original daily year
    approximation.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Positive integer. Default is 251.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns year_price_extremes_peak, year_price_extremes_floor, year_price_extremes_middle.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    year_price_extremes_peak:
        Current value of highest(high, length).
    year_price_extremes_floor:
        Current value of lowest(low, length).
    year_price_extremes_middle:
        Current value of (peak + floor) / 2.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['year_price_extremes_peak', 'year_price_extremes_floor', 'year_price_extremes_middle']] = bta.year_price_extremes(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.year_price_extremes(length=252, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("year_price_extremes", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(year_price_extremes)


if __name__ == "__main__":
    test()
