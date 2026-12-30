"""Days drop on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def days_drop(
    high: pd.Series,
    close: pd.Series,
    lag_bars: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure a prior high relative to the current close. The denominator is the current close, not the high."""
    positive(lag_bars=lag_bars)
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
    drop = 100 * (ratio(lag(high, lag_bars), close) - 1)
    mild = drop > 2.5
    medium = drop > 4
    large = drop > 6
    table = pd.DataFrame(
        {
            "days_drop_drop": drop,
            "days_drop_mild": mild.astype(int),
            "days_drop_medium": medium.astype(int),
            "days_drop_large": large.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


days_drop.__doc__ = """
Name:
    Days Drop

Description:
    Measure a prior high relative to the current close. The denominator is the current
    close, not the high.

Sources:
    SPX Days Drop by jroche1973, Pine v4, revision 237921 (MPL-2.0).
    https://www.tradingview.com/script/zHeNQ1ab/

Formula:
    drop = 100 * (ratio(lag(high, lag_bars), close) - 1)
    mild = drop > 2.5
    medium = drop > 4
    large = drop > 6

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    drop=3.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure a prior high relative to the current close. The denominator is the current
    close, not the high.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - close (pd.Series): Candle close values.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns days_drop_drop, days_drop_mild, days_drop_medium, days_drop_large.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    days_drop_drop:
        Current value of 100 * (ratio(lag(high, lag_bars), close) - 1).
    days_drop_mild:
        1 when true, otherwise 0. drop > 2.5.
    days_drop_medium:
        1 when true, otherwise 0. drop > 4.
    days_drop_large:
        1 when true, otherwise 0. drop > 6.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['days_drop_drop', 'days_drop_mild', 'days_drop_medium', 'days_drop_large']] = bta.days_drop(df['high'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.days_drop(lag_bars=4, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("days_drop", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(days_drop)


if __name__ == "__main__":
    test()
