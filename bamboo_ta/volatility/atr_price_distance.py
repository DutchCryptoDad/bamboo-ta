"""Closed-candle Atr Price Distance calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_price_distance(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Express absolute distance from the closing mean in Wilder ATR units."""
    positive(length=length, atr_length=atr_length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    distance = ratio(abs(close - mean(close, length)), chart_atr(high, low, close, atr_length))
    result = pd.DataFrame({"apd_distance": distance}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


atr_price_distance.__doc__ = """
Name:
    Atr Price Distance

Description:
    Express absolute distance from the closing mean in Wilder ATR units.

Sources:
    ATR_PPI by racer8, Pine v4, revision 200532 (MPL-2.0).
    https://www.tradingview.com/script/SbktUcqr/

Formula:
    distance = ratio(abs(close - mean(close, length)), chart_atr(high, low, close,
    atr_length))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: apd_distance=13.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Express absolute distance from the closing mean in Wilder ATR units. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - atr_length (int): Atr length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns apd_distance.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    apd_distance:
        Value of distance on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['apd_distance']] = bta.atr_price_distance(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.atr_price_distance(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_price_distance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_price_distance)


if __name__ == "__main__":
    test()
