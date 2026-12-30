"""Volatility Compression Breakout for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_compression_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    multiplier: float = 1.5,
    trend_length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require both an extreme excursion and a simultaneous change of EMA side."""
    positive(length=length, trend_length=trend_length)
    bounded(multiplier, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Expand SMA by scaled Wilder ATR14 and one population deviation.
    basis = mean(close, length)
    width = chart_atr(high, low, close, 14) * multiplier
    spread = width + deviation(close, length)
    distance = close - ema(close, trend_length)
    values = (
        basis,
        basis + width,
        basis - width,
        basis + spread,
        basis - spread,
        (high > basis + spread) & cross_up(distance),
        (low < basis - spread) & cross_down(distance),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "vcb_mid",
                    "vcb_upper",
                    "vcb_lower",
                    "vcb_break_high",
                    "vcb_break_low",
                    "vcb_up",
                    "vcb_down",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["vcb_up", "vcb_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_compression_breakout.__doc__ = """
Name:
    Volatility Compression Breakout

Description:
    Require both an extreme excursion and a simultaneous change of EMA side.

Sources:
    Volatility Compression Breakout by LeafAlgo, Pine v5, revision 1443 (MPL-2.0).
    https://www.tradingview.com/script/Lc8WH9UF-Volatility-Compression-Breakout/

Formula:
    Expand SMA by scaled Wilder ATR14 and one population deviation. Require complete ATR and
    SMA windows before a breakout.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Center. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 20.
    - multiplier (float): Width or scale coefficient. Default is 1.5.
    - trend_length (int): Trend EMA period. Default is 50.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vcb_mid, vcb_upper, vcb_lower, vcb_break_high, vcb_break_low,
    vcb_up, vcb_down. Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    vcb_mid:
        Center.
    vcb_upper:
        ATR upper limit.
    vcb_lower:
        ATR lower limit.
    vcb_break_high:
        Upper excursion threshold.
    vcb_break_low:
        Lower excursion threshold.
    vcb_up:
        High exceeds threshold on bullish EMA cross.
    vcb_down:
        Low breaks threshold on bearish EMA cross.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vcb_mid', 'vcb_upper', 'vcb_lower', 'vcb_break_high', 'vcb_break_low', 'vcb_up', 'vcb_down']] = bta.volatility_compression_breakout(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.volatility_compression_breakout(df['high'], df['low'], df['close'])
    feature = result['vcb_mid']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.volatility_compression_breakout(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_compression_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['vcb_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_compression_breakout)


if __name__ == "__main__":
    test()
