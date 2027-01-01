"""Closed-candle Volatility Zscore calculation."""

import pandas as pd

from bamboo_ta._pine_series import standard
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_zscore(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Standardize Wilder ATR using a rolling population deviation. The chart replaces undefined scores with zero."""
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
    unit = chart_atr(high, low, close, atr_length)
    value = standard(unit, length).fillna(0.0)
    result = pd.DataFrame({"volz_value": value}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_zscore.__doc__ = """
Name:
    Volatility Zscore

Description:
    Standardize Wilder ATR using a rolling population deviation. The chart replaces undefined
    scores with zero.

Sources:
    Volatility Z-Score [NovaLens] by NovaLens, Pine v6, revision 206022 (MPL-2.0).
    https://www.tradingview.com/script/XPCXWCGN/

Formula:
    unit = chart_atr(high, low, close, atr_length)
    value = standard(unit, length).fillna(0.0)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: volz_value=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Standardize Wilder ATR using a rolling population deviation. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - atr_length (int): Atr length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns volz_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    volz_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['volz_value']] = bta.volatility_zscore(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volatility_zscore(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_zscore", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_zscore)


if __name__ == "__main__":
    test()
