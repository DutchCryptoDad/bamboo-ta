"""Independent calculation for archive study 3981."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def wick_pressure_score(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 21,
    smooth: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate wick pressure score at candle close."""
    positive(period=period, smooth=smooth)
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

    # Divide the Hull average of squared close over high times low by its population deviation,
    # then apply a second Hull average.
    value = ratio(ratio(close, low), ratio(high, close))
    wick_score = ratio(hull(value, period), deviation(value, period))
    wick_signal = hull(wick_score, smooth)
    result = pd.DataFrame(
        {
            "wick_score": wick_score,
            "wick_signal": wick_signal,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


wick_pressure_score.__doc__ = """
Name:
    Wick Pressure/Close point inside the bar

Description:
    The second window defaults to 50. Use integer half and square-root windows.
    Earliest meaningful default value or event on a dense series: candle 24.
    The default signal starts on candle 79 when the score has no gaps.

Sources:
    venkatadora, Pine Script v5, archive 3981, revision 3995.
    https://www.tradingview.com/script/thwHBTry-Wick-Pressure-Close-point-inside-the-bar/

Formula:
    Divide the Hull average of squared close over high times low by its population
    deviation, then apply a second Hull average.

Availability:
    Leading missing rows on the default reference input: 23
    (wick_score); 78 (wick_signal). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read wick_score alongside wick_signal on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing period. Default is 21.
    - smooth (int): Smoothing window. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wick_score, wick_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    wick_score:
        Calculation in local variables: ratio(hull(value, period), deviation(value, period))
    wick_signal:
        Calculation in local variables: hull(wick_score, smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['wick_score', 'wick_signal']
    df[columns] = bta.wick_pressure_score(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.wick_pressure_score(period=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.wick_pressure_score(df['high'], df['low'], df['close'])
    feature = result['wick_score']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wick_pressure_score", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(wick_pressure_score)


if __name__ == "__main__":
    test()
