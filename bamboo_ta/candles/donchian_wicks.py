"""Closed-candle Donchian Wicks calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def donchian_wicks(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare wicks with carried bullish highs and bearish lows, preserving initial zero levels."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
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
    rising = high.where(close > open_).ffill().fillna(0.0)
    falling = low.where(close < open_).ffill().fillna(0.0)
    upper = highest(rising, length)
    lower = lowest(falling, length)
    top = high > upper
    bottom = low < lower
    result = pd.DataFrame(
        {
            "dcw_upper": upper,
            "dcw_lower": lower,
            "dcw_top": top.astype(int),
            "dcw_bottom": bottom.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


donchian_wicks.__doc__ = """
Name:
    Donchian Wicks

Description:
    Compare wicks with carried bullish highs and bearish lows, preserving initial zero levels.

Sources:
    Donchian Wicks by EvoSti_, Pine v4, revision 208353 (MPL-2.0).
    https://www.tradingview.com/script/ZROIzYgN/

Formula:
    rising = high.where(close > open_).ffill().fillna(0.0)
    falling = low.where(close < open_).ffill().fillna(0.0)
    upper = highest(rising, length)
    lower = lowest(falling, length)
    top = high > upper
    bottom = low < lower

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dcw_upper=0, dcw_lower=0, dcw_top=0, dcw_bottom=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare wicks with carried bullish highs and bearish lows, preserving initial zero levels.
    Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dcw_upper, dcw_lower, dcw_top, dcw_bottom.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dcw_upper:
        Value of upper on the current candle.
    dcw_lower:
        Value of lower on the current candle.
    dcw_top:
        Event flag for top (1 when true, otherwise 0).
    dcw_bottom:
        Event flag for bottom (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dcw_upper', 'dcw_lower', 'dcw_top', 'dcw_bottom']] = bta.donchian_wicks(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.donchian_wicks(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("donchian_wicks", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(donchian_wicks)


if __name__ == "__main__":
    test()
