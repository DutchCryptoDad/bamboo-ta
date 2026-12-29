"""Closed-bar calculation for archive study 95120."""
import pandas as pd

from bamboo_ta._pine_stats import ema, ratio, weighted
from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_momentum(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 5,
    window: int = 5,
    percentile: float = 50.0,
    weight: int = 38,
    smoothing: int = 23,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volume momentum."""
    positive(length=length, window=window, weight=weight, smoothing=smoothing)
    bounded(percentile, 0, 100)
    if any(verify_series(x, 1) is None for x in (open_, close, volume,)):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    signed = ratio(volume.where(close > open_, -volume), mean(volume, length))
    vol_momentum = ema(weighted(signed.rolling(window).quantile(percentile / 100), weight), smoothing)
    vm_up = cross_up(vol_momentum)
    vm_down = cross_down(vol_momentum)
    result = pd.DataFrame({
        "vol_momentum": vol_momentum,
        "vm_up": vm_up.astype(int),
        "vm_down": vm_down.astype(int),
    }, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_momentum.__doc__ = """
Name:
    Volume Momentum

Description:
    Closed-bar outputs for Volume Momentum [BackQuant].
    First finite candle on the reference path (one-based):
    vol_momentum=68.
    Event or state columns: vm_up, vm_down.

Sources:
    BackQuant, Pine Script v6, archive 95120, revision 186454.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/GZi1DSfx_Volume%20Momentum%20%5BBackQuant%5D.pine

Formula:
    EMA of weighted interpolated percentiles of signed relative volume.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 5.
    - window (int): Window in bars. Default is 5.
    - percentile (float): Percentile from 0 to 100. Default is 50.0.
    - weight (int): Weight in bars. Default is 38.
    - smoothing (int): Smoothing in bars. Default is 23.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vol_momentum, vm_up, vm_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vol_momentum', 'vm_up', 'vm_down']
    df[columns] = bta.volume_momentum(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_momentum(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_momentum)


if __name__ == "__main__":
    test()
