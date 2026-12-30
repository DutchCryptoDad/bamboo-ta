"""Edward dynamic channel on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import full_high, full_low, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def edward_dynamic_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    trend_length: int = 100,
    atr_length: int = 14,
    multiplier: float = 0.3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a close beyond the prior channel by an ATR buffer and on the correct side of the EMA. Unreachable same-bar retests are omitted."""
    positive(length=length)
    positive(trend_length=trend_length)
    positive(atr_length=atr_length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    upper = full_high(high, length)
    lower = full_low(low, length)
    trend = seeded_ema(close, trend_length)
    buffer = chart_atr(high, low, close, atr_length) * multiplier
    bull = (close > lag(upper) + buffer) & (close > trend)
    bear = (close < lag(lower) - buffer) & (close < trend)
    table = pd.DataFrame(
        {
            "edward_dynamic_channel_upper": upper,
            "edward_dynamic_channel_lower": lower,
            "edward_dynamic_channel_trend": trend,
            "edward_dynamic_channel_bull": bull.astype(int),
            "edward_dynamic_channel_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


edward_dynamic_channel.__doc__ = """
Name:
    Edward Dynamic Channel

Description:
    Require a close beyond the prior channel by an ATR buffer and on the correct side of
    the EMA. Unreachable same-bar retests are omitted.

Sources:
    Edward Smart Dynamic Channel Breakout by Jos-ProTrader, Pine v6, revision 168381 (MPL-2.0).
    https://www.tradingview.com/script/0nCBDmLj/

Formula:
    upper = full_high(high, length)
    lower = full_low(low, length)
    trend = seeded_ema(close, trend_length)
    buffer = chart_atr(high, low, close, atr_length) * multiplier
    bull = (close > lag(upper) + buffer) & (close > trend)
    bear = (close < lag(lower) - buffer) & (close < trend)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=19, lower=19, trend=99.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require a close beyond the prior channel by an ATR buffer and on the correct side of
    the EMA. Unreachable same-bar retests are omitted.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - trend_length (int): Trend length in bars. Positive integer. Default is 100.
    - atr_length (int): Atr length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 0.3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns edward_dynamic_channel_upper, edward_dynamic_channel_lower, edward_dynamic_channel_trend, edward_dynamic_channel_bull, edward_dynamic_channel_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    edward_dynamic_channel_upper:
        Current value of full_high(high, length).
    edward_dynamic_channel_lower:
        Current value of full_low(low, length).
    edward_dynamic_channel_trend:
        Current value of seeded_ema(close, trend_length).
    edward_dynamic_channel_bull:
        1 when true, otherwise 0. (close > lag(upper) + buffer) & (close > trend).
    edward_dynamic_channel_bear:
        1 when true, otherwise 0. (close < lag(lower) - buffer) & (close < trend).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['edward_dynamic_channel_upper', 'edward_dynamic_channel_lower', 'edward_dynamic_channel_trend', 'edward_dynamic_channel_bull', 'edward_dynamic_channel_bear']] = bta.edward_dynamic_channel(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.edward_dynamic_channel(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("edward_dynamic_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(edward_dynamic_channel)


if __name__ == "__main__":
    test()
