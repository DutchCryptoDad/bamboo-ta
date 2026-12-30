"""Closed-candle Volume Body Surge calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_body_surge(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    volume_factor: int = 2,
    body_factor: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Combine abnormal volume and body expansion with the direction of the close. Exclude order management."""
    positive(length=length, volume_factor=volume_factor, body_factor=body_factor)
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
    body = abs(close - open_)
    surge = (volume > mean(volume, length) * volume_factor) & (body > body.shift() * body_factor)
    bull = surge & (close > close.shift())
    bear = surge & (close < close.shift())
    result = pd.DataFrame(
        {"vbs_bull": bull.astype(int), "vbs_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_body_surge.__doc__ = """
Name:
    Volume Body Surge

Description:
    Combine abnormal volume and body expansion with the direction of the close. Exclude order
    management.

Sources:
    Volume Surge Breakout + TP/SL by Uncle_the_shooter, Pine v6, revision 168521 (MPL-2.0).
    https://www.tradingview.com/script/0ulFLumh/

Formula:
    body = abs(close - open_)
    surge = (volume > mean(volume, length) * volume_factor) & (body > body.shift() *
    body_factor)
    bull = surge & (close > close.shift())
    bear = surge & (close < close.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vbs_bull=0, vbs_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Combine abnormal volume and body expansion with the direction of the close. Read the
    current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - volume_factor (int): Volume multiplier. Default is 2.
    - body_factor (int): Body multiplier. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vbs_bull, vbs_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vbs_bull:
        Event flag for bull (1 when true, otherwise 0).
    vbs_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vbs_bull', 'vbs_bear']] = bta.volume_body_surge(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.volume_body_surge(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_body_surge", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_body_surge)


if __name__ == "__main__":
    test()
