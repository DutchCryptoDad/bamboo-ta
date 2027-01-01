"""Closed-candle Volume Reversals calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_reversals(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    depth: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Look for a reversal after consecutive one-sided bodies with volume between the prior two observations."""
    positive(depth=depth)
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
    body = close - open_
    activity = (volume < volume.shift()) & (volume > volume.shift(2))
    bull = (highest(body.shift(), depth) < 0) & (body > 0) & activity
    bear = (lowest(body.shift(), depth) > 0) & (body < 0) & activity
    result = pd.DataFrame(
        {"vrev_bull": bull.astype(int), "vrev_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_reversals.__doc__ = """
Name:
    Volume Reversals

Description:
    Look for a reversal after consecutive one-sided bodies with volume between the prior two
    observations.

Sources:
    Volume Reversals by EagleVSniper, Pine v5, revision 201279 (MPL-2.0).
    https://www.tradingview.com/script/TGCxLtAO/

Formula:
    body = close - open_
    activity = (volume < volume.shift()) & (volume > volume.shift(2))
    bull = (highest(body.shift(), depth) < 0) & (body > 0) & activity
    bear = (lowest(body.shift(), depth) > 0) & (body < 0) & activity

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vrev_bull=0, vrev_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Look for a reversal after consecutive one-sided bodies with volume between the prior two
    observations. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - depth (int): Depth in bars. Default is 4.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vrev_bull, vrev_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vrev_bull:
        Event flag for bull (1 when true, otherwise 0).
    vrev_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vrev_bull', 'vrev_bear']] = bta.volume_reversals(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_reversals(depth=5, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_reversals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_reversals)


if __name__ == "__main__":
    test()
