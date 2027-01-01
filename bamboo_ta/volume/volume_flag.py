"""Closed-bar Volume Flag calculation."""

import pandas as pd
from bamboo_ta._pine_windows import bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_flag(
    volume: pd.Series,
    multiple: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Volume Flag."""
    bounded(multiple, 0)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)
    # Flag volume strictly above a multiple of the previous candle. Preserve the alert
    # regardless of chart visibility.
    previous_volume = volume.shift()
    values = (previous_volume, volume > previous_volume * multiple)
    result = pd.DataFrame(
        dict(zip(["vflag_previous", "vflag_spike"], values, strict=True)), index=volume.index
    )
    for column in ["vflag_spike"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_flag.__doc__ = """
Name:
    Volume Flag

Description:
    Flag volume strictly above a multiple of the previous candle. Preserve the alert
    regardless of chart visibility.
    First non-missing values on the default reference path (one-based): vflag_previous=2, vflag_spike=1.

Sources:
    Feel_Long_KIM, Pine Script v5, archive 115093, revision 211170 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/br7VRx0o_Volume%20Flag.pine

Formula:
    Flag volume strictly above a multiple of the previous candle. Preserve the alert regardless of chart visibility.

Availability:
    Leading missing rows on the default reference input: 1
    (vflag_previous); 0 (vflag_spike). A zero flag can precede valid inputs. Evaluate signals
    on closed candles.

Interpretation:
    The spike flag requires strict excess over the prior volume times the multiplier. Exactly
    doubling volume does not trigger the default rule.

Parameters:
    - volume (pd.Series): Candle volume values.
    - multiple (float): Multiple. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vflag_previous, vflag_spike.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vflag_previous:
        Calculation in local variables: volume.shift()
    vflag_spike:
        Calculation in local variables: volume > previous_volume * multiple

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vflag_previous', 'vflag_spike']] = bta.volume_flag(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_flag(multiple=1.25, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volume_flag(df['volume'])
    feature = result['vflag_previous']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_flag", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_flag)


if __name__ == "__main__":
    test()
