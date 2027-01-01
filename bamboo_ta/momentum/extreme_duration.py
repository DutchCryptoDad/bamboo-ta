"""Independent calculation for archive study 5844."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def extreme_duration(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 8,
    upper: float = 65.0,
    lower: float = 35.0,
    duration: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate extreme duration at candle close."""
    positive(length=length, duration=duration)
    bounded(upper, 0, 100)
    bounded(lower, 0, 100)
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

    if not lower < 50 < upper:
        raise ValueError("thresholds must straddle 50")
    # Require consecutive extreme RSI readings, then a return between the threshold and 50 and a
    # test of the previous open.
    value = rsi(close, length)
    prior = value.shift()
    run = value.shift(2).rolling(duration)
    duration_buy = (low < open_.shift()) & (prior < 50) & (prior > lower) & (run.max() < lower)
    duration_sell = (high > open_.shift()) & (prior > 50) & (prior < upper) & (run.min() > upper)
    result = pd.DataFrame(
        {
            "duration_buy": duration_buy.astype(int),
            "duration_sell": duration_sell.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


extreme_duration.__doc__ = """
Name:
    K`s Extreme Duration

Description:
    The current low must fall below the prior open for a buy. The current high must
    exceed it for a sell.
    Earliest meaningful default value or event on a dense series: candle 15.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 5844, revision 5864.
    https://www.tradingview.com/script/LXYSLGAn-K-s-Extreme-Duration/

Formula:
    Require consecutive extreme RSI readings, then a return between the threshold
    and 50 and a test of the previous open.

Availability:
    Leading missing rows on the default reference input: 0
    (duration_buy, duration_sell). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read duration_buy, duration_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 8.
    - upper (float): Upper RSI threshold. Default is 65.0.
    - lower (float): Lower RSI threshold. Default is 35.0.
    - duration (int): Required extreme bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns duration_buy, duration_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    duration_buy:
        One when (low < open_.shift()) & (prior < 50) & (prior > lower) & (run.max() < lower),
        otherwise zero.
    duration_sell:
        One when (high > open_.shift()) & (prior > 50) & (prior < upper) & (run.min() > upper),
        otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['duration_buy', 'duration_sell']
    df[columns] = bta.extreme_duration(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.extreme_duration(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.extreme_duration(df['open'], df['high'], df['low'], df['close'])
    feature = result['duration_buy']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("extreme_duration", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(extreme_duration)


if __name__ == "__main__":
    test()
