"""Aegis power candles on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def aegis_power_candles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    smooth: int = 20,
    multiplier: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify candle bodies against a trend EMA and test Keltner breakouts confirmed by price direction."""
    positive(length=length)
    positive(smooth=smooth)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    basis = seeded_ema(close, length)
    width = multiplier * chart_atr(high, low, close, length)
    upper = basis + width
    lower = basis - width
    trend = seeded_ema(close, smooth)
    bull = (close > trend) & (close >= open_)
    bear = (close < trend) & (close <= open_)
    buy = cross_up(close - upper) & (close > trend)
    sell = cross_up(lower - close) & (close < trend)
    table = pd.DataFrame(
        {
            "aegis_power_candles_upper": upper,
            "aegis_power_candles_lower": lower,
            "aegis_power_candles_trend": trend,
            "aegis_power_candles_bull": bull.astype(int),
            "aegis_power_candles_bear": bear.astype(int),
            "aegis_power_candles_buy": buy.astype(int),
            "aegis_power_candles_sell": sell.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


aegis_power_candles.__doc__ = """
Name:
    Aegis Power Candles

Description:
    Classify candle bodies against a trend EMA and test Keltner breakouts confirmed by
    price direction.

Sources:
    Aegis Custom Trend Band & Power Candles [wjdtks255] by wjdtks255, Pine v6, revision 170949 (MPL-2.0).
    https://www.tradingview.com/script/2y4kcHXO/

Formula:
    basis = seeded_ema(close, length)
    width = multiplier * chart_atr(high, low, close, length)
    upper = basis + width
    lower = basis - width
    trend = seeded_ema(close, smooth)
    bull = (close > trend) & (close >= open_)
    bear = (close < trend) & (close <= open_)
    buy = cross_up(close - upper) & (close > trend)
    sell = cross_up(lower - close) & (close < trend)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=19, lower=19, trend=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Classify candle bodies against a trend EMA and test Keltner breakouts confirmed by
    price direction.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - smooth (int): Smooth in bars. Positive integer. Default is 20.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns aegis_power_candles_upper, aegis_power_candles_lower, aegis_power_candles_trend, aegis_power_candles_bull, aegis_power_candles_bear, aegis_power_candles_buy, aegis_power_candles_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    aegis_power_candles_upper:
        Current value of basis + width.
    aegis_power_candles_lower:
        Current value of basis - width.
    aegis_power_candles_trend:
        Current value of seeded_ema(close, smooth).
    aegis_power_candles_bull:
        1 when true, otherwise 0. (close > trend) & (close >= open_).
    aegis_power_candles_bear:
        1 when true, otherwise 0. (close < trend) & (close <= open_).
    aegis_power_candles_buy:
        1 when true, otherwise 0. cross_up(close - upper) & (close > trend).
    aegis_power_candles_sell:
        1 when true, otherwise 0. cross_up(lower - close) & (close < trend).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['aegis_power_candles_upper', 'aegis_power_candles_lower', 'aegis_power_candles_trend', 'aegis_power_candles_bull', 'aegis_power_candles_bear', 'aegis_power_candles_buy', 'aegis_power_candles_sell']] = bta.aegis_power_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.aegis_power_candles(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("aegis_power_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(aegis_power_candles)


if __name__ == "__main__":
    test()
