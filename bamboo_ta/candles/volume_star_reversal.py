"""Closed-candle Volume Star Reversal calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_star_reversal(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a large body, displaced small body and high-volume recovery through the first midpoint."""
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
    position = ratio(close - low, high - low)
    body = ratio(abs(open_ - close), high - low)
    mid = ((high + low) / 2).shift(2)
    active = (
        (volume > mean(volume, length))
        & (volume > volume.shift())
        & (volume > volume.shift(2))
        & (body.shift(2) > 0.5)
        & (body.shift() < 0.3)
    )
    morning = (
        active
        & (position.shift(2) < 0.4)
        & (low.shift() < low.shift(2))
        & (high.shift() < high.shift(2))
        & (position > 0.6)
        & (close > mid)
    )
    evening = (
        active
        & (position.shift(2) > 0.6)
        & (low.shift() > low.shift(2))
        & (high.shift() > high.shift(2))
        & (position < 0.4)
        & (close < mid)
    )
    result = pd.DataFrame(
        {"vsrvs_morning": morning.astype(int), "vsrvs_evening": evening.astype(int)},
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_star_reversal.__doc__ = """
Name:
    Volume Star Reversal

Description:
    Require a large body, displaced small body and high-volume recovery through the first
    midpoint.

Sources:
    Modified morning and evening stars by iitiantradingsage, Pine v5, revision 4775 (MPL-2.0).
    https://www.tradingview.com/script/8oMtRZ0R/

Formula:
    position = ratio(close - low, high - low)
    body = ratio(abs(open_ - close), high - low)
    mid = ((high + low) / 2).shift(2)
    active = (volume > mean(volume, length)) & (volume > volume.shift()) & (volume >
    volume.shift(2)) & (body.shift(2) > 0.5) & (body.shift() < 0.3)
    morning = active & (position.shift(2) < 0.4) & (low.shift() < low.shift(2)) &
    (high.shift() < high.shift(2)) & (position > 0.6) & (close > mid)
    evening = active & (position.shift(2) > 0.6) & (low.shift() > low.shift(2)) &
    (high.shift() > high.shift(2)) & (position < 0.4) & (close < mid)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vsrvs_morning=0, vsrvs_evening=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Require a large body, displaced small body and high-volume recovery through the first
    midpoint. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsrvs_morning, vsrvs_evening.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vsrvs_morning:
        Event flag for morning (1 when true, otherwise 0).
    vsrvs_evening:
        Event flag for evening (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vsrvs_morning', 'vsrvs_evening']] = bta.volume_star_reversal(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_star_reversal(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_star_reversal", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_star_reversal)


if __name__ == "__main__":
    test()
