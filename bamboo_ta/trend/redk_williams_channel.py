"""Closed-candle Redk Williams Channel calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def redk_williams_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 7,
    atr_length: int = 66,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Offset the trailing range midpoint by 2.236 chart ATR units. Exclude the display state."""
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
    center = (highest(high, length) + lowest(low, length)) / 2
    width = 2.236 * chart_atr(high, low, close, atr_length)
    upper = center + width
    lower = center - width
    result = pd.DataFrame(
        {"rwc_center": center, "rwc_upper": upper, "rwc_lower": lower}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


redk_williams_channel.__doc__ = """
Name:
    Redk Williams Channel

Description:
    Offset the trailing range midpoint by 2.236 chart ATR units. Exclude the display state.

Sources:
    RedK_Larry William's Trend by RedKTrader, Pine v4, revision 186176 (MPL-2.0).
    https://www.tradingview.com/script/GLaLQX5l/

Formula:
    center = (highest(high, length) + lowest(low, length)) / 2
    width = 2.236 * chart_atr(high, low, close, atr_length)
    upper = center + width
    lower = center - width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rwc_center=0, rwc_upper=65, rwc_lower=65.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Offset the trailing range midpoint by 2.236 chart ATR units. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - atr_length (int): Atr length in bars. Default is 66.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rwc_center, rwc_upper, rwc_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rwc_center:
        Value of center on the current candle.
    rwc_upper:
        Value of upper on the current candle.
    rwc_lower:
        Value of lower on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rwc_center', 'rwc_upper', 'rwc_lower']] = bta.redk_williams_channel(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.redk_williams_channel(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("redk_williams_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(redk_williams_channel)


if __name__ == "__main__":
    test()
