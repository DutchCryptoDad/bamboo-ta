"""Closed-bar calculation for archive study 112784."""

import pandas as pd

from bamboo_ta._pine_series import location, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def elemental_force(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate elemental force."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Mean absolute close and midpoint movement times centered two-bar close location.
    mid = (high + low) / 2
    force = close.diff().abs() + mid.diff().abs()
    elemental_force_value = mean(force * (location(close, high, low, 2) - 0.5), length)
    result = pd.DataFrame(
        {
            "elemental_force_value": elemental_force_value,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


elemental_force.__doc__ = """
Name:
    Elemental Force

Description:
    Closed-bar outputs for Elemental Force Oscillator.
    First finite candle on the reference path (one-based):
    elemental_force_value=11.

Sources:
    racer8, Pine Script v4, archive 112784, revision 208296.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ZOnecTPc_Elemental%20Force%20Oscillator.pine

Formula:
    Mean absolute close and midpoint movement times centered two-bar close location.

Availability:
    Leading missing rows on the default reference input: 10
    (elemental_force_value). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Use elemental_force_value as the Elemental Force output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns elemental_force_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    elemental_force_value:
        Calculation in local variables: mean(force * (location(close, high, low, 2) - 0.5),
        length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['elemental_force_value']
    df[columns] = bta.elemental_force(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.elemental_force(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.elemental_force(df['high'], df['low'], df['close'])
    feature = result['elemental_force_value']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("elemental_force", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(elemental_force)


if __name__ == "__main__":
    test()
