"""Closed-bar Current Band Crossings calculation."""

import pandas as pd
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def current_band_crossings(
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Current Band Crossings."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    # Compare both prior and current close with the current basis for entries and current inner
    # bands for exits. Outer bands use twice the width.
    basis = mean(close, length)
    width = deviation(close, length) * multiplier
    upper_band = basis + width
    lower_band = basis - width
    previous_close = close.shift()
    values = (
        basis,
        upper_band,
        lower_band,
        basis + 2 * width,
        basis - 2 * width,
        (previous_close < basis) & (close > basis),
        (previous_close > basis) & (close < basis),
        (previous_close < upper_band) & (close > upper_band),
        (previous_close > lower_band) & (close < lower_band),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "cbc_basis",
                    "cbc_upper",
                    "cbc_lower",
                    "cbc_outer_high",
                    "cbc_outer_low",
                    "cbc_long",
                    "cbc_short",
                    "cbc_long_exit",
                    "cbc_short_exit",
                ],
                values,
                strict=True,
            )
        ),
        index=close.index,
    )
    for column in ["cbc_long", "cbc_short", "cbc_long_exit", "cbc_short_exit"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


current_band_crossings.__doc__ = """
Name:
    Current Band Crossings

Description:
    Compare both prior and current close with the current basis for entries and current inner
    bands for exits. Outer bands use twice the width.
    First non-missing values on the default reference path (one-based): cbc_basis=20, cbc_upper=20, cbc_lower=20, cbc_outer_high=20, cbc_outer_low=20, cbc_long=1, cbc_short=1, cbc_long_exit=1, cbc_short_exit=1.

Sources:
    cwagoner78, Pine Script v4, archive 89311, revision 179306 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/AJPg95Ii_CDub%27s%20BolBands%20Setup.pine

Formula:
    Compare both prior and current close with the current basis for entries and current inner bands for exits. Outer bands use twice the width.

Availability:
    Leading missing rows on the default reference input: 19
    (cbc_basis, cbc_upper, cbc_lower, cbc_outer_high, cbc_outer_low); 0 (cbc_long, cbc_short,
    cbc_long_exit, cbc_short_exit). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Long and short require strict crossings of today's basis. Long exit crosses above today's
    upper line and short exit below today's lower line. Equality does not qualify.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cbc_basis, cbc_upper, cbc_lower, cbc_outer_high, cbc_outer_low, cbc_long, cbc_short, cbc_long_exit, cbc_short_exit.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cbc_basis:
        Calculation in local variables: mean(close, length)
    cbc_upper:
        Calculation in local variables: basis + width
    cbc_lower:
        Calculation in local variables: basis - width
    cbc_outer_high:
        Calculation in local variables: basis + 2 * width
    cbc_outer_low:
        Calculation in local variables: basis - 2 * width
    cbc_long:
        Calculation in local variables: (previous_close < basis) & (close > basis)
    cbc_short:
        Calculation in local variables: (previous_close > basis) & (close < basis)
    cbc_long_exit:
        Calculation in local variables: (previous_close < upper_band) & (close > upper_band)
    cbc_short_exit:
        Calculation in local variables: (previous_close > lower_band) & (close < lower_band)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cbc_basis', 'cbc_upper', 'cbc_lower', 'cbc_outer_high', 'cbc_outer_low', 'cbc_long', 'cbc_short', 'cbc_long_exit', 'cbc_short_exit']] = bta.current_band_crossings(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.current_band_crossings(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.current_band_crossings(df['close'])
    feature = result['cbc_basis']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("current_band_crossings", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(current_band_crossings)


if __name__ == "__main__":
    test()
