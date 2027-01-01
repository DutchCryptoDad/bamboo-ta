"""Closed-bar Smoothed Volume Roc calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean, roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def smoothed_volume_roc(
    volume: pd.Series,
    length: int = 3,
    smooth: int = 25,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Smoothed Volume ROC."""
    positive(length=length, smooth=smooth)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)
    # Smooth percentage volume change over a lag with a simple average.
    volume_change = roc(volume, length)
    values = (volume_change, mean(volume_change, smooth))
    result = pd.DataFrame(
        dict(zip(["svroc_roc", "svroc_mean"], values, strict=True)), index=volume.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


smoothed_volume_roc.__doc__ = """
Name:
    Smoothed Volume ROC

Description:
    Smooth percentage volume change over a lag with a simple average.
    First non-missing values on the default reference path (one-based): svroc_roc=4, svroc_mean=28.

Sources:
    mehtabsond, Pine Script v4, archive 133523, revision 234223 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/w1t08DaP_Volume%20ROC.pine

Formula:
    Smooth percentage volume change over a lag with a simple average.

Availability:
    Leading missing rows on the default reference input: 3
    (svroc_roc); 27 (svroc_mean). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    ROC measures percentage change from the lagged volume and mean smooths that rate. A zero
    lagged volume produces an undefined rate.

Parameters:
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 3.
    - smooth (int): Smooth in bars. Default is 25.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns svroc_roc, svroc_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    svroc_roc:
        Calculation in local variables: roc(volume, length)
    svroc_mean:
        Calculation in local variables: mean(volume_change, smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['svroc_roc', 'svroc_mean']] = bta.smoothed_volume_roc(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.smoothed_volume_roc(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.smoothed_volume_roc(df['volume'])
    feature = result['svroc_roc']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smoothed_volume_roc", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(smoothed_volume_roc)


if __name__ == "__main__":
    test()
