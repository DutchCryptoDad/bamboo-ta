"""Coefficient variation bands on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import regime
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def coefficient_variation_bands(
    close: pd.Series,
    length: int = 46,
    window: int = 31,
    upper_mult: float = 1.2,
    lower_mult: float = 0.3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Use dispersion relative to a separate moving mean to build asymmetric bands. Direction persists inside the channel."""
    positive(length=length)
    positive(window=window)
    bounded(upper_mult, 0)
    bounded(lower_mult, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    center = mean(close, length)
    coefficient = ratio(deviation(close, window), center)
    upper = center + center * coefficient * upper_mult
    lower = center - center * coefficient * lower_mult
    direction = regime(close > upper, close < lower)
    table = pd.DataFrame(
        {
            "coefficient_variation_bands_center": center,
            "coefficient_variation_bands_coefficient": coefficient,
            "coefficient_variation_bands_upper": upper,
            "coefficient_variation_bands_lower": lower,
            "coefficient_variation_bands_direction": direction.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


coefficient_variation_bands.__doc__ = """
Name:
    Coefficient Variation Bands

Description:
    Use dispersion relative to a separate moving mean to build asymmetric bands.
    Direction persists inside the channel.

Sources:
    COV Bands ~ C H I P A by C_H_I_P_A, Pine v6, revision 170405 (MPL-2.0).
    https://www.tradingview.com/script/2VyRIJGW/

Formula:
    center = mean(close, length)
    coefficient = ratio(deviation(close, window), center)
    upper = center + center * coefficient * upper_mult
    lower = center - center * coefficient * lower_mult
    direction = regime(close > upper, close < lower)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    center=45, coefficient=45, upper=45, lower=45.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Use dispersion relative to a separate moving mean to build asymmetric bands.
    Direction persists inside the channel.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 46.
    - window (int): Window in bars. Positive integer. Default is 31.
    - upper_mult (float): Nonnegative upper mult. Default is 1.2.
    - lower_mult (float): Nonnegative lower mult. Default is 0.3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns coefficient_variation_bands_center, coefficient_variation_bands_coefficient, coefficient_variation_bands_upper, coefficient_variation_bands_lower, coefficient_variation_bands_direction.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    coefficient_variation_bands_center:
        Current value of mean(close, length).
    coefficient_variation_bands_coefficient:
        Current value of ratio(deviation(close, window), center).
    coefficient_variation_bands_upper:
        Current value of center + center * coefficient * upper_mult.
    coefficient_variation_bands_lower:
        Current value of center - center * coefficient * lower_mult.
    coefficient_variation_bands_direction:
        1 when true, otherwise 0. regime(close > upper, close < lower).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['coefficient_variation_bands_center', 'coefficient_variation_bands_coefficient', 'coefficient_variation_bands_upper', 'coefficient_variation_bands_lower', 'coefficient_variation_bands_direction']] = bta.coefficient_variation_bands(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.coefficient_variation_bands(length=47, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("coefficient_variation_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(coefficient_variation_bands)


if __name__ == "__main__":
    test()
