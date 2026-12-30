"""Deltalex on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import highest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def deltalex(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Scale signed close movement by its largest absolute change and the close location in the true range."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    move = close - lag(close)
    strength = ratio(move, highest(abs(move), length))
    ceiling = maximum(high, lag(close))
    floor = minimum(low, lag(close))
    bear = ratio(ceiling - close, ceiling - floor)
    delta = volume * strength * choose(move > 0, 1 - bear, bear)
    table = pd.DataFrame({"deltalex_strength": strength, "deltalex_delta": delta}, index=high.index)
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


deltalex.__doc__ = """
Name:
    Deltalex

Description:
    Scale signed close movement by its largest absolute change and the close location in
    the true range.

Sources:
    Deltalex by Alex_Dyuk, Pine v4, revision 215881 (MPL-2.0).
    https://www.tradingview.com/script/fyOFuxYk/

Formula:
    move = close - lag(close)
    strength = ratio(move, highest(abs(move), length))
    ceiling = maximum(high, lag(close))
    floor = minimum(low, lag(close))
    bear = ratio(ceiling - close, ceiling - floor)
    delta = volume * strength * choose(move > 0, 1 - bear, bear)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    strength=1, delta=1.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Scale signed close movement by its largest absolute change and the close location in
    the true range.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns deltalex_strength, deltalex_delta.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    deltalex_strength:
        Current value of ratio(move, highest(abs(move), length)).
    deltalex_delta:
        Current value of volume * strength * choose(move > 0, 1 - bear, bear).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['deltalex_strength', 'deltalex_delta']] = bta.deltalex(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.deltalex(length=4, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("deltalex", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(deltalex)


if __name__ == "__main__":
    test()
