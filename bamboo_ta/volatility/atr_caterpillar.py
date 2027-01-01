"""Closed-candle Atr Caterpillar calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_caterpillar(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track single and double ATR boundaries around the closing average."""
    positive(length=length)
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
    center = mean(close, length)
    width = chart_atr(high, low, close, length)
    upper = center + width
    lower = center - width
    stop_high = center + 2 * width
    stop_low = center - 2 * width
    result = pd.DataFrame(
        {
            "atcp_center": center,
            "atcp_upper": upper,
            "atcp_lower": lower,
            "atcp_stop_high": stop_high,
            "atcp_stop_low": stop_low,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


atr_caterpillar.__doc__ = """
Name:
    Atr Caterpillar

Description:
    Track single and double ATR boundaries around the closing average.

Sources:
    cATRpillar by Obi-wanClintobe, Pine v4, revision 197376 (MPL-2.0).
    https://www.tradingview.com/script/PxUBWxaK/

Formula:
    center = mean(close, length)
    width = chart_atr(high, low, close, length)
    upper = center + width
    lower = center - width
    stop_high = center + 2 * width
    stop_low = center - 2 * width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: atcp_center=29, atcp_upper=29, atcp_lower=29, atcp_stop_high=29, atcp_stop_low=29.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Track single and double ATR boundaries around the closing average. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atcp_center, atcp_upper, atcp_lower, atcp_stop_high, atcp_stop_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    atcp_center:
        Value of center on the current candle.
    atcp_upper:
        Value of upper on the current candle.
    atcp_lower:
        Value of lower on the current candle.
    atcp_stop_high:
        Value of stop high on the current candle.
    atcp_stop_low:
        Value of stop low on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['atcp_center', 'atcp_upper', 'atcp_lower', 'atcp_stop_high', 'atcp_stop_low']] = bta.atr_caterpillar(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.atr_caterpillar(length=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_caterpillar", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_caterpillar)


if __name__ == "__main__":
    test()
