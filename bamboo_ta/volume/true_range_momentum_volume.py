"""Closed-candle True Range Momentum Volume calculation."""

import pandas as pd

from bamboo_ta._chart_windows import raw_span
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def true_range_momentum_volume(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 13,
    smoothing: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Scale momentum by average true range times average volume. True range starts on the second candle."""
    positive(length=length, smoothing=smoothing)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    cost = mean(raw_span(high, low, close), length) * mean(volume, length)
    value = 1000 * ratio(close - close.shift(length), cost)
    signal = mean(value, smoothing)
    result = pd.DataFrame({"trmv_value": value, "trmv_signal": signal}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


true_range_momentum_volume.__doc__ = """
Name:
    True Range Momentum Volume

Description:
    Scale momentum by average true range times average volume. True range starts on the second
    candle.

Sources:
    Indicator: True Range Momentum Volume [xQT5] by xQT5, Pine v4, revision 206553 (MPL-2.0).
    https://www.tradingview.com/script/XsfHLXD6/

Formula:
    cost = mean(raw_span(high, low, close), length) * mean(volume, length)
    value = 1000 * ratio(close - close.shift(length), cost)
    signal = mean(value, smoothing)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: trmv_value=13, trmv_signal=15.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Scale momentum by average true range times average volume. Read the current row before
    applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 13.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trmv_value, trmv_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    trmv_value:
        Value of value on the current candle.
    trmv_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trmv_value', 'trmv_signal']] = bta.true_range_momentum_volume(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.true_range_momentum_volume(length=15, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("true_range_momentum_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(true_range_momentum_volume)


if __name__ == "__main__":
    test()
