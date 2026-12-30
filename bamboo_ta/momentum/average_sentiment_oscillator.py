"""Independent calculation for archive study 50596."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def average_sentiment_oscillator(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    mode: int = 0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate average sentiment oscillator at candle close."""
    positive(length=length)
    if isinstance(mode, bool) or not isinstance(mode, (int, np.integer)):
        raise ValueError("mode must be an integer")
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    if mode not in (0, 1, 2):
        raise ValueError("mode must be 0, 1 or 2")
    if length > 100:
        raise ValueError("length must be at most 100")

    def pressure(top, bottom):
        scale = 50 / (top - bottom).replace(0, 1)
        return ((close - bottom + (top - open_)) * scale, (top - close + (open_ - bottom)) * scale)

    # Average bullish and bearish pressure from the current range and the trailing range using
    # the current open for both.
    individual = pressure(high, low)
    group = pressure(high.rolling(length).max(), low.rolling(length).min())
    bull, bear = (
        (x + y) / 2 if mode == 0 else x if mode == 1 else y for x, y in zip(individual, group)
    )
    aso_bulls = bull.rolling(length).mean()
    aso_bears = bear.rolling(length).mean()
    result = pd.DataFrame(
        {
            "aso_bulls": aso_bulls,
            "aso_bears": aso_bears,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


average_sentiment_oscillator.__doc__ = """
Name:
    Average Sentiment Oscillator

Description:
    Mode 0 blends the two measures, 1 uses the candle and 2 uses the group. A zero
    span uses one.
    Earliest meaningful default value or event on a dense series: candle 19.

Sources:
    KivancOzbilgic, Pine Script v4, archive 50596, revision 92545.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/gists/akando42/d2eeb8cc2974cd06a051cd12421b113e.pine

Formula:
    Average bullish and bearish pressure from the current range and the trailing
    range using the current open for both.

Availability:
    Leading missing rows on the default reference input: 18
    (aso_bulls, aso_bears). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read aso_bulls alongside aso_bears on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 10.
    - mode (int): Pressure mode (0, 1 or 2). Default is 0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aso_bulls, aso_bears.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    aso_bulls:
        Calculation in local variables: bull.rolling(length).mean()
    aso_bears:
        Calculation in local variables: bear.rolling(length).mean()

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['aso_bulls', 'aso_bears']
    df[columns] = bta.average_sentiment_oscillator(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.average_sentiment_oscillator(length=6, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.average_sentiment_oscillator(df['open'], df['high'], df['low'], df['close'])
    feature = result['aso_bulls']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("average_sentiment_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(average_sentiment_oscillator)


if __name__ == "__main__":
    test()
