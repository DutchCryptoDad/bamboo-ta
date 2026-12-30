"""Closed-candle Volume Spike Direction calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_spike_direction(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 89,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify positive volume surprises reaching half the trailing maximum by body direction. Exclude zone drawings."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    relative = 80 * ratio(volume, highest(volume, length))
    surprise = relative - ema(relative, 21)
    spike = (surprise > 0) & (surprise >= highest(surprise, length) / 2)
    bull = spike & (close > open_)
    bear = spike & (close < open_)
    result = pd.DataFrame(
        {"vspd_surprise": surprise, "vspd_bull": bull.astype(int), "vspd_bear": bear.astype(int)},
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_spike_direction.__doc__ = """
Name:
    Volume Spike Direction

Description:
    Classify positive volume surprises reaching half the trailing maximum by body direction.
    Exclude zone drawings.

Sources:
    Volume Spike Retracement by RickSimpson, Pine v5, revision 4728 (MPL-2.0).
    https://www.tradingview.com/script/1bmPQFS6/

Formula:
    relative = 80 * ratio(volume, highest(volume, length))
    surprise = relative - ema(relative, 21)
    spike = (surprise > 0) & (surprise >= highest(surprise, length) / 2)
    bull = spike & (close > open_)
    bear = spike & (close < open_)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vspd_surprise=0, vspd_bull=0, vspd_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Classify positive volume surprises reaching half the trailing maximum by body direction.
    Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 89.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vspd_surprise, vspd_bull, vspd_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vspd_surprise:
        Value of surprise on the current candle.
    vspd_bull:
        Event flag for bull (1 when true, otherwise 0).
    vspd_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vspd_surprise', 'vspd_bull', 'vspd_bear']] = bta.volume_spike_direction(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_spike_direction(length=91, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_spike_direction", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_spike_direction)


if __name__ == "__main__":
    test()
