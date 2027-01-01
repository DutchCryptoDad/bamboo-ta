"""Closed-candle Exponential Deviation Width calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def exponential_deviation_width(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Divide the width of a two-sided exponential absolute deviation envelope by its EMA center."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    basis = ema(close, length)
    spread = ema(abs(basis - close), length)
    width = 4 * ratio(spread, basis)
    result = pd.DataFrame({"edw_width": width}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


exponential_deviation_width.__doc__ = """
Name:
    Exponential Deviation Width

Description:
    Divide the width of a two-sided exponential absolute deviation envelope by its EMA center.

Sources:
    Exponential Deviation Bands Width [ChuckBanger] by ChuckBanger, Pine v4, revision 198909 (MPL-2.0).
    https://www.tradingview.com/script/RCzOVSK1/

Formula:
    basis = ema(close, length)
    spread = ema(abs(basis - close), length)
    width = 4 * ratio(spread, basis)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: edw_width=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Divide the width of a two-sided exponential absolute deviation envelope by its EMA center.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns edw_width.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    edw_width:
        Value of width on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['edw_width']] = bta.exponential_deviation_width(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.exponential_deviation_width(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exponential_deviation_width", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(exponential_deviation_width)


if __name__ == "__main__":
    test()
