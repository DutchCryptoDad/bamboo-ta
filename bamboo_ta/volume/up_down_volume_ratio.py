"""Independent calculation for archive study 63717."""
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def up_down_volume_ratio(
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate up down volume ratio at candle close."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close, volume,)):
        return None
    close = close.astype(float)
    volume = volume.astype(float)

    change = close.diff()
    up = volume.where(change > 0, 0).rolling(length).sum()
    down = volume.where(change < 0, 0).rolling(length).sum()
    up_down_volume_ratio = ratio(up, down)
    result = pd.DataFrame({
        "up_down_volume_ratio": up_down_volume_ratio,
    })
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


up_down_volume_ratio.__doc__ = """
Name:
    Up/Dn Volume Ratio

Description:
    Unchanged closes contribute to neither side. No down volume means an undefined
    ratio.
    Earliest meaningful default value or event on a dense series: candle 50.

Sources:
    teamtomkins23, Pine Script v5, archive 63717, revision 138809.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/n8rzz/trading-view-indicators/up-down-volume-ratio.pine

Formula:
    Divide rolling volume on rising closes by rolling volume on falling closes.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns up_down_volume_ratio.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['up_down_volume_ratio']
    df[columns] = bta.up_down_volume_ratio(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.up_down_volume_ratio(length=15, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(up_down_volume_ratio)


if __name__ == "__main__":
    test()
