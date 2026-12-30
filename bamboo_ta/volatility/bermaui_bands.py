"""Closed-candle Bermaui Bands calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bermaui_bands(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Locate smoothed price dispersion in its own reversed trailing range. The index is a fraction."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    center = mean(close, length)
    spread = deviation(center, length)
    index = ratio(
        highest(spread, length) - spread, highest(spread, length) - lowest(spread, length)
    )
    result = pd.DataFrame({"berm_center": center, "berm_index": index}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bermaui_bands.__doc__ = """
Name:
    Bermaui Bands

Description:
    Locate smoothed price dispersion in its own reversed trailing range. The index is a
    fraction.

Sources:
    Bermaui Bands by ImNotHere213, Pine v4, revision 173303 (MPL-2.0).
    https://www.tradingview.com/script/51cJAEo5/

Formula:
    center = mean(close, length)
    spread = deviation(center, length)
    index = ratio(highest(spread, length) - spread, highest(spread, length) - lowest(spread,
    length))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: berm_center=19, berm_index=39.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Locate smoothed price dispersion in its own reversed trailing range. Read the current row
    before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns berm_center, berm_index.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    berm_center:
        Value of center on the current candle.
    berm_index:
        Value of index on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['berm_center', 'berm_index']] = bta.bermaui_bands(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.bermaui_bands(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bermaui_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bermaui_bands)


if __name__ == "__main__":
    test()
