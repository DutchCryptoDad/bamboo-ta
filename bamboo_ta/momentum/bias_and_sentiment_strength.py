"""Closed-candle Bias And Sentiment Strength calculations."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import ema
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bias_and_sentiment_strength(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    volume_length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare six independently scaled sentiment components without collapsing their signs."""
    positive(volume_length=volume_length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    mid = (high + low) * 0.5
    x = (high + low + close) / 3
    spread = ema(close, 12) - ema(close, 26)
    strength = rsi(close, 14)
    floor = low.rolling(21).min()
    k = mean(ratio(100 * (close - floor), high.rolling(21).max() - floor), 14)
    values = (
        2 * (spread - ema(spread, 9)),
        strength.where((strength == 0) | (strength == 100), strength - 50) / 5,
        (k - mean(k, 14)) * 0.15,
        (mean(mid, 5) - mean(mid, 34)) * 0.6,
        seeded_rma(mid, 5) - seeded_rma(mid, 13),
        ratio(mean(x * volume, volume_length), mean(volume, volume_length))
        - mean(x, volume_length),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["bass_macd", "bass_rsi", "bass_stoch", "bass_ao", "bass_gator", "bass_volume"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bias_and_sentiment_strength.__doc__ = """
Name:
    Bias And Sentiment Strength

Description:
    Compare six independently scaled sentiment components without collapsing their signs.

Sources:
    Bias And Sentiment Strength (BASS) Indicator by mattzab by mattzab, Pine v4, revision 193036 (MPL-2.0).
    https://www.tradingview.com/script/MEKxYFt0-Bias-And-Sentiment-Strength-BASS-Indicator-by-mattzab/

Formula:
    Use the default unit scales. Double the 12/26/9 EMA histogram. Center 14-bar RSI except at
    the source endpoints. Smooth a 21-bar stochastic twice over 14 bars. Compare midpoint
    averages and volume weighted typical price. Each component starts when its own windows are
    ready.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Double MACD histogram. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - volume_length (int): Volume length period. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bass_macd, bass_rsi, bass_stoch, bass_ao, bass_gator, bass_volume.
    Empty input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    bass_macd:
        Double MACD histogram.
    bass_rsi:
        Scaled RSI.
    bass_stoch:
        Stochastic histogram.
    bass_ao:
        Scaled awesome oscillator.
    bass_gator:
        Five minus thirteen bar Wilder midpoint.
    bass_volume:
        Volume weighted minus simple typical price.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bass_macd', 'bass_rsi', 'bass_stoch', 'bass_ao', 'bass_gator', 'bass_volume']] = bta.bias_and_sentiment_strength(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.bias_and_sentiment_strength(df['high'], df['low'], df['close'], df['volume'])
    feature = result['bass_macd']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.bias_and_sentiment_strength(volume_length=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bias_and_sentiment_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bias_and_sentiment_strength)


if __name__ == "__main__":
    test()
