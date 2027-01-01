"""Closed-candle Stopping Volume calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stopping_volume(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect bullish bodies below thirty percent of a wick on high volume. Preserve the bullish body condition on both sides."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    body = close - open_
    active = (volume > mean(volume, length) * 1.49) & (body > 0)
    bottom = active & (ratio(body, open_ - low) < 0.3)
    top = active & (ratio(body, high - close) < 0.3)
    result = pd.DataFrame(
        {"svf_bottom": bottom.astype(int), "svf_top": top.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


stopping_volume.__doc__ = """
Name:
    Stopping Volume

Description:
    Detect bullish bodies below thirty percent of a wick on high volume. Preserve the bullish
    body condition on both sides.

Sources:
    Stopping Volume Finder (Reversals) by Bcullen175, Pine v5, revision 3328 (MPL-2.0).
    https://www.tradingview.com/script/H0DZ6DaF/

Formula:
    body = close - open_
    active = (volume > mean(volume, length) * 1.49) & (body > 0)
    bottom = active & (ratio(body, open_ - low) < 0.3)
    top = active & (ratio(body, high - close) < 0.3)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: svf_bottom=0, svf_top=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Detect bullish bodies below thirty percent of a wick on high volume. Read the current row
    before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns svf_bottom, svf_top.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    svf_bottom:
        Event flag for bottom (1 when true, otherwise 0).
    svf_top:
        Event flag for top (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['svf_bottom', 'svf_top']] = bta.stopping_volume(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.stopping_volume(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stopping_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stopping_volume)


if __name__ == "__main__":
    test()
