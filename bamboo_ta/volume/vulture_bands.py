"""Closed-bar Vulture Bands calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vulture_bands(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 14,
    inner: float = 1.0,
    outer: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Vulture Bands."""
    positive(length=length)
    bounded(inner, 0)
    bounded(outer, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    volume = volume.astype(float)
    # Place two pairs of population deviation bands around the rolling mean of volume per unit
    # of candle range.
    volume_density = ratio(volume, high - low)
    basis = mean(volume_density, length)
    spread = deviation(volume_density, length)
    values = (
        volume_density,
        basis,
        basis + spread * inner,
        basis - spread * inner,
        basis + spread * outer,
        basis - spread * outer,
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "vul_value",
                    "vul_mean",
                    "vul_upper",
                    "vul_lower",
                    "vul_outer_high",
                    "vul_outer_low",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


vulture_bands.__doc__ = """
Name:
    Vulture Bands

Description:
    Place two pairs of population deviation bands around the rolling mean of volume per unit
    of candle range.
    First non-missing values on the default reference path (one-based): vul_value=1, vul_mean=14, vul_upper=14, vul_lower=14, vul_outer_high=14, vul_outer_low=14.

Sources:
    drkevinong, Pine Script v6, archive 80815, revision 168906 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/1E9ozgq7_Vulture%202.0.pine

Formula:
    Place two pairs of population deviation bands around the rolling mean of volume per unit of candle range.

Availability:
    Leading missing rows on the default reference input: 0
    (vul_value); 13 (vul_mean, vul_upper, vul_lower, vul_outer_high, vul_outer_low). A zero
    flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    The raw value is volume per price unit. A move above the outer high identifies unusually
    heavy trading within a narrow range. A zero range makes density undefined.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - inner (float): Inner. Default is 1.0.
    - outer (float): Outer. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vul_value, vul_mean, vul_upper, vul_lower, vul_outer_high, vul_outer_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vul_value:
        Calculation in local variables: ratio(volume, high - low)
    vul_mean:
        Calculation in local variables: mean(volume_density, length)
    vul_upper:
        Calculation in local variables: basis + spread * inner
    vul_lower:
        Calculation in local variables: basis - spread * inner
    vul_outer_high:
        Calculation in local variables: basis + spread * outer
    vul_outer_low:
        Calculation in local variables: basis - spread * outer

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vul_value', 'vul_mean', 'vul_upper', 'vul_lower', 'vul_outer_high', 'vul_outer_low']] = bta.vulture_bands(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.vulture_bands(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.vulture_bands(df['high'], df['low'], df['volume'])
    feature = result['vul_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vulture_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vulture_bands)


if __name__ == "__main__":
    test()
