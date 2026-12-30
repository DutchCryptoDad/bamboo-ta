"""Closed-bar calculation for archive study 133104."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import cross_down, cross_up, highest, location, lowest, mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def donchian_squeeze(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    smoothing: int = 5,
    lookback: int = 200,
    upper: float = 80.0,
    lower: float = 20.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate donchian squeeze."""
    positive(length=length, smoothing=smoothing, lookback=lookback)
    bounded(upper, 0, 100)
    bounded(lower, 0, 100)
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

    # Inverted range position of smoothed percentage Donchian width with neutral fallback.
    top = highest(high, length)
    bottom = lowest(low, length)
    width = mean(200 * ratio(top - bottom, top + bottom), smoothing)
    dc_squeeze = (100 - 100 * location(width, width, width, lookback)).fillna(50)
    dc_compress = cross_up(dc_squeeze - upper)
    dc_expand = cross_down(dc_squeeze - lower)
    result = pd.DataFrame(
        {
            "dc_squeeze": dc_squeeze,
            "dc_compress": dc_compress.astype(int),
            "dc_expand": dc_expand.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


donchian_squeeze.__doc__ = """
Name:
    Donchian Squeeze

Description:
    Closed-bar outputs for Donchian Squeeze Oscillator.
    First finite candle on the reference path (one-based):
    dc_squeeze=1.
    Event or state columns: dc_compress, dc_expand.

Sources:
    cgrmetin, Pine Script v6, archive 133104, revision 233679.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vXyERoAG_Donchian%20Squeeze%20Oscillator.pine

Formula:
    Inverted range position of smoothed percentage Donchian width with neutral fallback.

Availability:
    Leading missing rows on the default reference input: 0
    (dc_squeeze, dc_compress, dc_expand). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read dc_squeeze alongside dc_compress on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 20.
    - smoothing (int): Smoothing in bars. Default is 5.
    - lookback (int): Lookback in bars. Default is 200.
    - upper (float): Upper coefficient. Default is 80.0.
    - lower (float): Lower coefficient. Default is 20.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dc_squeeze, dc_compress, dc_expand.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dc_squeeze:
        Calculation in local variables: (100 - 100 * location(width, width, width,
        lookback)).fillna(50)
    dc_compress:
        One when cross_up(dc_squeeze - upper), otherwise zero.
    dc_expand:
        One when cross_down(dc_squeeze - lower), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dc_squeeze', 'dc_compress', 'dc_expand']
    df[columns] = bta.donchian_squeeze(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.donchian_squeeze(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.donchian_squeeze(df['high'], df['low'])
    feature = result['dc_squeeze']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("donchian_squeeze", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(donchian_squeeze)


if __name__ == "__main__":
    test()
