"""Closed-candle Z Trend Channel calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import deviation, ema, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def z_trend_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    smoothing: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Gate smoothed typical-price z-score reentries with the exponentially smoothed change."""
    positive(length=length, smoothing=smoothing)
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
    price = (high + low + close) / 3
    center = mean(price, length)
    width = deviation(price, length)
    upper = center + 2 * width
    lower = center - 2 * width
    score = ema(ratio(price - center, width), smoothing)
    slope = ema(score - score.shift(), 20)
    bull = cross_up(score + 2) & (slope > -0.1)
    bear = cross_down(score - 2) & (slope < 0.1)
    result = pd.DataFrame(
        {
            "ztc_upper": upper,
            "ztc_lower": lower,
            "ztc_score": score,
            "ztc_bull": bull.astype(int),
            "ztc_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


z_trend_channel.__doc__ = """
Name:
    Z Trend Channel

Description:
    Gate smoothed typical-price z-score reentries with the exponentially smoothed change.

Sources:
    Z-Score Trend Channels [BackQuant] by BackQuant, Pine v6, revision 190036 (MPL-2.0).
    https://www.tradingview.com/script/JeCb0ftz/

Formula:
    price = (high + low + close) / 3
    center = mean(price, length)
    width = deviation(price, length)
    upper = center + 2 * width
    lower = center - 2 * width
    score = ema(ratio(price - center, width), smoothing)
    slope = ema(score - score.shift(), 20)
    bull = cross_up(score + 2) & (slope > -0.1)
    bear = cross_down(score - 2) & (slope < 0.1)

Availability:
    EMA seeds use the first complete window. Closed candles only. Leading missing bars on the deterministic baseline: ztc_upper=49, ztc_lower=49, ztc_score=53, ztc_bull=0, ztc_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Gate smoothed typical-price z-score reentries with the exponentially smoothed change. Read
    the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - smoothing (int): Smoothing in bars. Default is 5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ztc_upper, ztc_lower, ztc_score, ztc_bull, ztc_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ztc_upper:
        Value of upper on the current candle.
    ztc_lower:
        Value of lower on the current candle.
    ztc_score:
        Value of score on the current candle.
    ztc_bull:
        Event flag for bull (1 when true, otherwise 0).
    ztc_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ztc_upper', 'ztc_lower', 'ztc_score', 'ztc_bull', 'ztc_bear']] = bta.z_trend_channel(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.z_trend_channel(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("z_trend_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(z_trend_channel)


if __name__ == "__main__":
    test()
