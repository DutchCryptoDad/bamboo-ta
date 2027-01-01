"""Closed-candle Volume Climax calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_climax(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a half-range body, twice chart ATR, a doubled previous range and a three-bar volume surge."""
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
    width = high - low
    body = abs(close - open_)
    event = (
        (ratio(body, width) >= 0.5)
        & (width >= 2 * chart_atr(high, low, close, length))
        & (volume > 2 * volume.shift(3))
        & (width > 2 * width.shift())
    )
    result = pd.DataFrame({"vcl_event": event.astype(int)}, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_climax.__doc__ = """
Name:
    Volume Climax

Description:
    Require a half-range body, twice chart ATR, a doubled previous range and a three-bar
    volume surge.

Sources:
    Buying climax and Selling climax by Shauryam_or, Pine v5, revision 5446 (MPL-2.0).
    https://www.tradingview.com/script/PJsnQ8ou/

Formula:
    width = high - low
    body = abs(close - open_)
    event = (ratio(body, width) >= 0.5) & (width >= 2 * chart_atr(high, low, close, length)) &
    (volume > 2 * volume.shift(3)) & (width > 2 * width.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vcl_event=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require a half-range body, twice chart ATR, a doubled previous range and a three-bar
    volume surge. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vcl_event.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vcl_event:
        Event flag for event (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vcl_event']] = bta.volume_climax(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_climax(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_climax", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_climax)


if __name__ == "__main__":
    test()
