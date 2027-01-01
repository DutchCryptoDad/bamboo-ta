"""Closed-bar Rolling Volume Peak calculation."""

import pandas as pd
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_volume_peak(
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Rolling Volume Peak."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)
    # Compare current volume with the inclusive maximum. Ties qualify after a full window.
    peak_volume = volume.rolling(length).max()
    values = (peak_volume, volume == peak_volume)
    result = pd.DataFrame(
        dict(zip(["rvp_peak", "rvp_at_peak"], values, strict=True)), index=volume.index
    )
    for column in ["rvp_at_peak"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_volume_peak.__doc__ = """
Name:
    Rolling Volume Peak

Description:
    Compare current volume with the inclusive maximum. Ties qualify after a full window.
    First non-missing values on the default reference path (one-based): rvp_peak=14, rvp_at_peak=1.

Sources:
    mikhail_marka, Pine Script v6, archive 84714, revision 173630 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/5J2ZiP77_Biggest%20Volume.pine

Formula:
    Compare current volume with the inclusive maximum. Ties qualify after a full window.

Availability:
    Leading missing rows on the default reference input: 13
    (rvp_peak); 0 (rvp_at_peak). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    At peak is one for a new or tied maximum, including consecutive ties. The first possible
    default event is on bar 14 after a full volume window.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rvp_peak, rvp_at_peak.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rvp_peak:
        Calculation in local variables: volume.rolling(length).max()
    rvp_at_peak:
        Calculation in local variables: volume == peak_volume

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rvp_peak', 'rvp_at_peak']] = bta.rolling_volume_peak(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.rolling_volume_peak(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.rolling_volume_peak(df['volume'])
    feature = result['rvp_peak']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_volume_peak", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Extrema require complete windows. Undefined ratios
    remain missing. Signals are zero during warm-up.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_volume_peak)


if __name__ == "__main__":
    test()
