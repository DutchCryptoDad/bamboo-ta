"""Closed-candle Volume Volatility Strength calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_volatility_strength(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Weight the signed ATR distance to the price EMA by relative exponential volume."""
    positive(length=length)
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
    distance = ratio(close - ema(close, length), chart_atr(high, low, close, length))
    value = distance * ratio(volume, ema(volume, length))
    result = pd.DataFrame({"vvstr_value": value}, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_volatility_strength.__doc__ = """
Name:
    Volume Volatility Strength

Description:
    Weight the signed ATR distance to the price EMA by relative exponential volume.

Sources:
    Trend Strength with Volatility and Volume [ST] by ArionSoteTrader, Pine v5, revision 187890 (MPL-2.0).
    https://www.tradingview.com/script/HlCFTBSP/

Formula:
    distance = ratio(close - ema(close, length), chart_atr(high, low, close, length))
    value = distance * ratio(volume, ema(volume, length))

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vvstr_value=13.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Weight the signed ATR distance to the price EMA by relative exponential volume. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vvstr_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vvstr_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vvstr_value']] = bta.volume_volatility_strength(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_volatility_strength(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_volatility_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_volatility_strength)


if __name__ == "__main__":
    test()
