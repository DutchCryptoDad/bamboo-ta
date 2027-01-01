"""Closed-bar calculation for archive study 104450."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def demarker(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate demarker."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)

    # Fraction of upward high extensions in total directional extensions.
    up = mean(high.diff().clip(lower=0).fillna(0), length)
    down = mean((-low.diff()).clip(lower=0).fillna(0), length)
    dem = ratio(up, up + down)
    result = pd.DataFrame(
        {
            "dem": dem,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


demarker.__doc__ = """
Name:
    Demarker

Description:
    Closed-bar outputs for DeM Indicator.
    First finite candle on the reference path (one-based):
    dem=14.

Sources:
    vsov, Pine Script v5, archive 104450, revision 197990.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/QSxjfO53_DeM%20Indicator.pine

Formula:
    Fraction of upward high extensions in total directional extensions.

Availability:
    Leading missing rows on the default reference input: 13
    (dem). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use dem as the Demarker output. Compare consecutive valid observations on the original
    candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dem.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dem:
        Calculation in local variables: ratio(up, up + down)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dem']
    df[columns] = bta.demarker(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.demarker(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.demarker(df['high'], df['low'])
    feature = result['dem']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("demarker", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(demarker)


if __name__ == "__main__":
    test()
