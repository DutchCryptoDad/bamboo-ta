"""Closed-bar Volume Deviation Zones calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_deviation_zones(
    volume: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)

    vdz_mean = mean(volume, length)
    vdz_upper = vdz_mean + multiplier * deviation(volume, length)
    vdz_less = (volume < vdz_mean).astype(int)
    vdz_more = ((volume > vdz_mean) & (volume < vdz_upper)).astype(int)
    vdz_climax = (volume > vdz_upper).astype(int)
    result = pd.DataFrame({
        "vdz_mean": vdz_mean,
        "vdz_upper": vdz_upper,
        "vdz_less": vdz_less,
        "vdz_more": vdz_more,
        "vdz_climax": vdz_climax,
    }, index=volume.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_deviation_zones.__doc__ = """
Name:
    Volume Deviation Zones

Description:
    Closed-bar calculations for Volume with SD+2.
    First finite candle on the reference path (one-based): vdz_mean=20, vdz_upper=20, vdz_less=1, vdz_more=1, vdz_climax=1.

Sources:
    WaveRiders, Pine Script v4, archive 115507, revision 211697 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/cKkD67bs_Volume%20with%20SD%2B2.pine

Formula:
    Classify volume using strict comparisons against its mean and upper population deviation band.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vdz_mean, vdz_upper, vdz_less, vdz_more, vdz_climax.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vdz_mean', 'vdz_upper', 'vdz_less', 'vdz_more', 'vdz_climax']] = bta.volume_deviation_zones(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_deviation_zones(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_deviation_zones)


if __name__ == "__main__":
    test()
