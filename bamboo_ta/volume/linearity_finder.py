"""Closed-bar calculation for archive study 4597."""

import pandas as pd

from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_series import location, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def linearity_finder(
    close: pd.Series,
    volume: pd.Series,
    length: int = 24,
    mixing: int = 1000,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate linearity finder."""
    positive(length=length, mixing=mixing)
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

    # Stochastic location of mean volume and closing price deviation.
    vol = mean(volume, length)
    dev = deviation(close, length)
    lf_volume = 100 * location(vol, vol, vol, mixing)
    lf_deviation = 100 * location(dev, dev, dev, mixing)
    result = pd.DataFrame(
        {
            "lf_volume": lf_volume,
            "lf_deviation": lf_deviation,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


linearity_finder.__doc__ = """
Name:
    Linearity Finder

Description:
    Closed-bar outputs for LinearityFinder.
    First finite candle on the reference path (one-based):
    lf_volume=25, lf_deviation=25.

Sources:
    AlexD169, Pine Script v5, archive 4597, revision 4611.
    https://www.tradingview.com/script/F7I6y83D-linearityfinder/

Formula:
    Stochastic location of mean volume and closing price deviation.

Availability:
    Leading missing rows on the default reference input: 24
    (lf_volume, lf_deviation). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read lf_volume alongside lf_deviation on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 24.
    - mixing (int): Mixing in bars. Default is 1000.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lf_volume, lf_deviation.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lf_volume:
        Calculation in local variables: 100 * location(vol, vol, vol, mixing)
    lf_deviation:
        Calculation in local variables: 100 * location(dev, dev, dev, mixing)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['lf_volume', 'lf_deviation']
    df[columns] = bta.linearity_finder(df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.linearity_finder(length=26, mixing=40, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.linearity_finder(df['close'], df['volume'])
    feature = result['lf_volume']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("linearity_finder", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(linearity_finder)


if __name__ == "__main__":
    test()
