"""Closed-bar Variation Oscillator calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def variation_oscillator(
    close: pd.Series,
    length: int = 10,
    basis_length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Variation Oscillator."""
    positive(length=length, basis_length=basis_length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Subtract a rolling mean from the coefficient of variation expressed in percent.
    vo_coefficient = ratio(100 * deviation(close, length), mean(close, length))
    vo_change = vo_coefficient - mean(vo_coefficient, basis_length)
    result = pd.DataFrame(
        {
            "vo_coefficient": vo_coefficient,
            "vo_change": vo_change,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


variation_oscillator.__doc__ = """
Name:
    Variation Oscillator

Description:
    Subtract a rolling mean from the coefficient of variation expressed in percent.
    First non-missing values on the default reference path (one-based): vo_coefficient=10, vo_change=59.

Sources:
    racer8, Pine Script v4, archive 86713, revision 176117 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/7W9wsPkG_Variation%20Oscillator.pine

Formula:
    Subtract a rolling mean from the coefficient of variation expressed in percent.

Availability:
    Leading missing rows on the default reference input: 9
    (vo_coefficient); 58 (vo_change). A zero flag can precede valid inputs. Evaluate signals
    on closed candles.

Interpretation:
    Read vo_coefficient alongside vo_change on the same row. The individual fields are
    described below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - basis_length (int): Basis length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vo_coefficient, vo_change.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vo_coefficient:
        Calculation in local variables: ratio(100 * deviation(close, length), mean(close, length))
    vo_change:
        Calculation in local variables: vo_coefficient - mean(vo_coefficient, basis_length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vo_coefficient', 'vo_change']] = bta.variation_oscillator(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.variation_oscillator(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.variation_oscillator(df['close'])
    feature = result['vo_coefficient']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("variation_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(variation_oscillator)


if __name__ == "__main__":
    test()
