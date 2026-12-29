"""Closed-bar calculation for archive study 109436."""
import pandas as pd

from bamboo_ta._pine_series import highest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def breakout_volume(
    volume: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate breakout volume."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)

    prior_volume_peak = highest(volume, length).shift()
    volume_breakout = volume > prior_volume_peak
    result = pd.DataFrame({
        "prior_volume_peak": prior_volume_peak,
        "volume_breakout": volume_breakout.astype(int),
    }, index=volume.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


breakout_volume.__doc__ = """
Name:
    Breakout Volume

Description:
    Closed-bar outputs for Breakout Volume.
    First finite candle on the reference path (one-based):
    prior_volume_peak=2.
    Event or state columns: volume_breakout.

Sources:
    racer8, Pine Script v4, archive 109436, revision 204123.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/VmfHaNHX_Breakout%20Volume.pine

Formula:
    Compare volume to the prior rolling maximum.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns prior_volume_peak, volume_breakout.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['prior_volume_peak', 'volume_breakout']
    df[columns] = bta.breakout_volume(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.breakout_volume(length=52, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breakout_volume)


if __name__ == "__main__":
    test()
