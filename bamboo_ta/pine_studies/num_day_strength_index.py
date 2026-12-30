"""Num day strength index on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def num_day_strength_index(
    close: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the percentile of the close between trailing closing extrema and mark midpoint transitions."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = stoch(close, close, close, length)
    rise = cross_up(strength - 50)
    fall = cross_up(50 - strength)
    table = pd.DataFrame(
        {
            "num_day_strength_index_strength": strength,
            "num_day_strength_index_rise": rise.astype(int),
            "num_day_strength_index_fall": fall.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


num_day_strength_index.__doc__ = """
Name:
    Num Day Strength Index

Description:
    Measure the percentile of the close between trailing closing extrema and mark
    midpoint transitions.

Sources:
    [LunaOwl] 強度指數 (Num-Day Strength Index, NDSI) by LunaOwl, Pine v4, revision 191325 (MPL-2.0).
    https://www.tradingview.com/script/KnbwECFT/

Formula:
    strength = stoch(close, close, close, length)
    rise = cross_up(strength - 50)
    fall = cross_up(50 - strength)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    strength=1.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure the percentile of the close between trailing closing extrema and mark
    midpoint transitions.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 100.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns num_day_strength_index_strength, num_day_strength_index_rise, num_day_strength_index_fall.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    num_day_strength_index_strength:
        Current value of stoch(close, close, close, length).
    num_day_strength_index_rise:
        1 when true, otherwise 0. cross_up(strength - 50).
    num_day_strength_index_fall:
        1 when true, otherwise 0. cross_up(50 - strength).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['num_day_strength_index_strength', 'num_day_strength_index_rise', 'num_day_strength_index_fall']] = bta.num_day_strength_index(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.num_day_strength_index(length=101, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("num_day_strength_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(num_day_strength_index)


if __name__ == "__main__":
    test()
