"""Closed-bar Trailing Average Dollar Volume calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trailing_average_dollar_volume(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Trailing Average Dollar Volume."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)

    # Average close times base volume in quote currency units.
    tadv = mean(close * volume, length)
    result = pd.DataFrame(
        {
            "tadv": tadv,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trailing_average_dollar_volume.__doc__ = """
Name:
    Trailing Average Dollar Volume

Description:
    Average close times base volume in quote currency units.
    First non-missing values on the default reference path (one-based): tadv=20.

Sources:
    joshdm_94, Pine Script v5, archive 113764, revision 209513 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/aPFmSv42_Trailing%20Average%20%24%20Volume.pine

Formula:
    Average close times base volume in quote currency units.

Availability:
    Leading missing rows on the default reference input: 19
    (tadv). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use tadv as the Trailing Average Dollar Volume output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tadv.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    tadv:
        Calculation in local variables: mean(close * volume, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tadv']] = bta.trailing_average_dollar_volume(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.trailing_average_dollar_volume(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.trailing_average_dollar_volume(df['close'], df['volume'])
    feature = result['tadv']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trailing_average_dollar_volume", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trailing_average_dollar_volume)


if __name__ == "__main__":
    test()
