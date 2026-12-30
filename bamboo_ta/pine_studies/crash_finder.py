"""Crash finder on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def crash_finder(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    scale: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure percentage recovery off the low and upside excursion from the open. The optional scaling changes units."""
    bounded(scale, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    bear = scale * ratio(close - low, low)
    bull = scale * ratio(high - open_, open_)
    table = pd.DataFrame({"crash_finder_bear": bear, "crash_finder_bull": bull}, index=open_.index)
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


crash_finder.__doc__ = """
Name:
    Crash Finder

Description:
    Measure percentage recovery off the low and upside excursion from the open. The
    optional scaling changes units.

Sources:
    Crash Finder by LouisSugunaFX, Pine v4, revision 176846 (MPL-2.0).
    https://www.tradingview.com/script/89MkIeq1/

Formula:
    bear = scale * ratio(close - low, low)
    bull = scale * ratio(high - open_, open_)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    bear=0, bull=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure percentage recovery off the low and upside excursion from the open. The
    optional scaling changes units.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - scale (float): Nonnegative scale. Default is 100.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns crash_finder_bear, crash_finder_bull.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    crash_finder_bear:
        Current value of scale * ratio(close - low, low).
    crash_finder_bull:
        Current value of scale * ratio(high - open_, open_).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['crash_finder_bear', 'crash_finder_bull']] = bta.crash_finder(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.crash_finder(scale=110.0, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("crash_finder", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(crash_finder)


if __name__ == "__main__":
    test()
