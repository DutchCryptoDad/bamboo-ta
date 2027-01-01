"""Closed-bar Spread Deviation Bands calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def spread_deviation_bands(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    inner: float = 1.0,
    outer: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Spread Deviation Bands."""
    positive(length=length)
    bounded(inner, 0)
    bounded(outer, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Place two pairs of population deviation bands around the rolling mean of candle range.
    bar_range = high - low
    basis = mean(bar_range, length)
    spread = deviation(bar_range, length)
    values = (
        bar_range,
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
                    "sdb_value",
                    "sdb_mean",
                    "sdb_upper",
                    "sdb_lower",
                    "sdb_outer_high",
                    "sdb_outer_low",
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


spread_deviation_bands.__doc__ = """
Name:
    Spread Deviation Bands

Description:
    Place two pairs of population deviation bands around the rolling mean of candle range.
    First non-missing values on the default reference path (one-based): sdb_value=1, sdb_mean=14, sdb_upper=14, sdb_lower=14, sdb_outer_high=14, sdb_outer_low=14.

Sources:
    drkevinong, Pine Script v6, archive 134919, revision 235990 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/xafRZ0tI_Spread%202.0.pine

Formula:
    Place two pairs of population deviation bands around the rolling mean of candle range.

Availability:
    Leading missing rows on the default reference input: 0
    (sdb_value); 13 (sdb_mean, sdb_upper, sdb_lower, sdb_outer_high, sdb_outer_low). A zero
    flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Compare candle range to its average and the two pairs of bounds. A range above the upper
    lines indicates expansion regardless of candle direction.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 14.
    - inner (float): Inner. Default is 1.0.
    - outer (float): Outer. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sdb_value, sdb_mean, sdb_upper, sdb_lower, sdb_outer_high, sdb_outer_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sdb_value:
        Calculation in local variables: high - low
    sdb_mean:
        Calculation in local variables: mean(bar_range, length)
    sdb_upper:
        Calculation in local variables: basis + spread * inner
    sdb_lower:
        Calculation in local variables: basis - spread * inner
    sdb_outer_high:
        Calculation in local variables: basis + spread * outer
    sdb_outer_low:
        Calculation in local variables: basis - spread * outer

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sdb_value', 'sdb_mean', 'sdb_upper', 'sdb_lower', 'sdb_outer_high', 'sdb_outer_low']] = bta.spread_deviation_bands(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.spread_deviation_bands(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.spread_deviation_bands(df['high'], df['low'])
    feature = result['sdb_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("spread_deviation_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(spread_deviation_bands)


if __name__ == "__main__":
    test()
