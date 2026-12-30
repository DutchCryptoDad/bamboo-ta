"""Independent calculation for archive study 104792."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dahl_oscillator(
    close: pd.Series,
    length: int = 55,
    lag: int = 15,
    smooth: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate dahl oscillator at candle close."""
    positive(length=length, lag=lag, smooth=smooth)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Normalize a lagged SMA change within its rolling range and smooth the percentage with an
    # EMA seeded by the first smooth valid percentages. Missing inputs produce a missing output
    # and leave the running state unchanged.
    delta = close.rolling(length).mean().diff(lag)
    window = delta.rolling(smooth, min_periods=1)
    bottom = window.min()
    dahl = 100 * ema(ratio(delta - bottom, window.max() - bottom), smooth)
    result = pd.DataFrame(
        {
            "dahl": dahl,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dahl_oscillator.__doc__ = """
Name:
    Dahl Oscillator

Description:
    A flat denominator produces no EMA update. The original lag and smoothing are 15
    and 14.
    Earliest meaningful default value or event on a dense series: candle 84.

Sources:
    ceyhun, Pine Script v4, archive 104792, revision 198414.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/Qna3gMqE_Dahl%20Oscillator.pine

Formula:
    Normalize a lagged SMA change within its rolling range and smooth the percentage
    with an EMA seeded by the first smooth valid percentages. Missing inputs
    produce a missing output and leave the running state unchanged.

Availability:
    Leading missing rows on the default reference input: 83
    (dahl). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use dahl as the Dahl Oscillator output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 55.
    - lag (int): Difference lag. Default is 15.
    - smooth (int): Smoothing window. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dahl.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dahl:
        Calculation in local variables: 100 * ema(ratio(delta - bottom, window.max() - bottom),
        smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dahl']
    df[columns] = bta.dahl_oscillator(df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.dahl_oscillator(length=24, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.dahl_oscillator(df['close'])
    feature = result['dahl']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dahl_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dahl_oscillator)


if __name__ == "__main__":
    test()
