"""Closed-candle Volume Spike Rsi calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_spike_rsi(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    multiplier: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Gate first entries into RSI extremes with a simultaneous volume spike."""
    positive(length=length, multiplier=multiplier)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    value = rsi(close, length)
    spike = volume > mean(volume, length) * multiplier
    bull = spike & (value <= 25) & (value.shift() > 25)
    bear = spike & (value >= 75) & (value.shift() < 75)
    result = pd.DataFrame(
        {"vsri_value": value, "vsri_bull": bull.astype(int), "vsri_bear": bear.astype(int)},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_spike_rsi.__doc__ = """
Name:
    Volume Spike Rsi

Description:
    Gate first entries into RSI extremes with a simultaneous volume spike.

Sources:
    Volume Spike RSI by xxattaxx, Pine v4, revision 226551 (MPL-2.0).
    https://www.tradingview.com/script/pGPyzyhm/

Formula:
    value = rsi(close, length)
    spike = volume > mean(volume, length) * multiplier
    bull = spike & (value <= 25) & (value.shift() > 25)
    bear = spike & (value >= 75) & (value.shift() < 75)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vsri_value=20, vsri_bull=0, vsri_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Gate first entries into RSI extremes with a simultaneous volume spike. Read the current
    row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - multiplier (int): Volume multiplier. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsri_value, vsri_bull, vsri_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vsri_value:
        Value of value on the current candle.
    vsri_bull:
        Event flag for bull (1 when true, otherwise 0).
    vsri_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vsri_value', 'vsri_bull', 'vsri_bear']] = bta.volume_spike_rsi(df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_spike_rsi(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_spike_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_spike_rsi)


if __name__ == "__main__":
    test()
