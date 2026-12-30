"""Closed-bar Vffv calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vffv(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (high, low, volume,)):
        return None
    high = high.astype(float)
    low = low.astype(float)
    volume = volume.astype(float)

    _span = high - low
    fv = ratio(_span, volume) * 100
    vf_est = ratio(volume, highest(high, length) - lowest(low, length)) / 1000
    vf = ratio(volume, _span) / 10000
    vffv = ratio(vf, fv)
    result = pd.DataFrame({
        "fv": fv,
        "vf_est": vf_est,
        "vf": vf,
        "vffv": vffv,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


vffv.__doc__ = """
Name:
    Vffv

Description:
    Closed-bar calculations for VFFV.
    First finite candle on the reference path (one-based): fv=1, vf_est=1, vf=1, vffv=1.

Sources:
    Rezazade, Pine Script v4, archive 133168, revision 233765 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vbt9y7Ex_VFFV.pine

Formula:
    Scale candle range per volume by 100, volume per rolling range by 1/1000 and volume per bar range by 1/10000. Divide the latter by the first.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 9.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fv, vf_est, vf, vffv.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fv', 'vf_est', 'vf', 'vffv']] = bta.vffv(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.vffv(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vffv)


if __name__ == "__main__":
    test()
