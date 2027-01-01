"""Engulfing band trend on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import ema, lag, prior
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def engulfing_band_trend(
    open_: pd.Series,
    close: pd.Series,
    length: int = 20,
    trend_length: int = 200,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure engulfing reversals against current or previous EMA direction. The bands are contextual, not a required trigger."""
    positive(length=length)
    positive(trend_length=trend_length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    trend = ema(close, trend_length)
    basis = mean(close, length)
    width = multiplier * deviation(close, length)
    upper = basis + width
    lower = basis - width
    bull = (
        ((close > trend) | prior(close > trend)) & (close >= lag(open_)) & (lag(close) < lag(open_))
    )
    bear = (
        ((close < trend) | prior(close < trend)) & (close <= lag(open_)) & (lag(close) > lag(open_))
    )
    table = pd.DataFrame(
        {
            "engulfing_band_trend_trend": trend,
            "engulfing_band_trend_upper": upper,
            "engulfing_band_trend_lower": lower,
            "engulfing_band_trend_bull": bull.astype(int),
            "engulfing_band_trend_bear": bear.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


engulfing_band_trend.__doc__ = """
Name:
    Engulfing Band Trend

Description:
    Measure engulfing reversals against current or previous EMA direction. The bands are
    contextual, not a required trigger.

Sources:
    BB and Engulfing Candle Pattern by STOCKPUS, Pine v4, revision 176964 (MPL-2.0).
    https://www.tradingview.com/script/8GjfISdR/

Formula:
    trend = ema(close, trend_length)
    basis = mean(close, length)
    width = multiplier * deviation(close, length)
    upper = basis + width
    lower = basis - width
    bull = ((close > trend) | prior(close > trend)) & (close >= lag(open_)) &
    (lag(close) < lag(open_))
    bear = ((close < trend) | prior(close < trend)) & (close <= lag(open_)) &
    (lag(close) > lag(open_))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    trend=0, upper=19, lower=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure engulfing reversals against current or previous EMA direction. The bands are
    contextual, not a required trigger.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - trend_length (int): Trend length in bars. Positive integer. Default is 200.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns engulfing_band_trend_trend, engulfing_band_trend_upper, engulfing_band_trend_lower, engulfing_band_trend_bull, engulfing_band_trend_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    engulfing_band_trend_trend:
        Current value of ema(close, trend_length).
    engulfing_band_trend_upper:
        Current value of basis + width.
    engulfing_band_trend_lower:
        Current value of basis - width.
    engulfing_band_trend_bull:
        1 when true, otherwise 0. ((close > trend) | prior(close > trend)) & (close
        >= lag(open_)) & (lag(close) < lag(open_)).
    engulfing_band_trend_bear:
        1 when true, otherwise 0. ((close < trend) | prior(close < trend)) & (close
        <= lag(open_)) & (lag(close) > lag(open_)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['engulfing_band_trend_trend', 'engulfing_band_trend_upper', 'engulfing_band_trend_lower', 'engulfing_band_trend_bull', 'engulfing_band_trend_bear']] = bta.engulfing_band_trend(df['open'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.engulfing_band_trend(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("engulfing_band_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(engulfing_band_trend)


if __name__ == "__main__":
    test()
