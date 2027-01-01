"""Closed-bar calculation for archive study 123326."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ema, rsi
from bamboo_ta._pine_series import blend, standard
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fear_greed_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    volume_length: int = 14,
    w_atr: float = 1.0,
    w_macd: float = 1.0,
    w_rsi: float = 1.0,
    w_volume: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate fear greed oscillator."""
    positive(length=length, fast=fast, slow=slow, signal=signal, volume_length=volume_length)
    bounded(w_atr, -np.inf)
    bounded(w_macd, -np.inf)
    bounded(w_rsi, -np.inf)
    bounded(w_volume, -np.inf)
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

    # Weighted mean of standardized ATR, MACD histogram, RSI and volume.
    spread = ema(close, fast) - ema(close, slow)
    total = w_atr + w_macd + w_rsi + w_volume
    fear_greed = blend(
        total,
        w_atr * standard(chart_atr(high, low, close, length), length)
        + w_macd * standard(spread - ema(spread, signal), length)
        + w_rsi * standard(rsi(close, length), length)
        + w_volume * standard(volume, volume_length),
    )
    result = pd.DataFrame(
        {
            "fear_greed": fear_greed,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fear_greed_oscillator.__doc__ = """
Name:
    Fear Greed Oscillator

Description:
    Closed-bar outputs for Fear and Greed Oscillator.
    First finite candle on the reference path (one-based):
    fear_greed=47.

Sources:
    MADALGO, Pine Script v5, archive 123326, revision 221493.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/kwCBE3Ql_Fear%20and%20Greed%20Oscillator.pine

Formula:
    Weighted mean of standardized ATR, MACD histogram, RSI and volume.

Availability:
    Leading missing rows on the default reference input: 46
    (fear_greed). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use fear_greed as the Fear Greed Oscillator output. Compare consecutive valid observations
    on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 14.
    - fast (int): Fast in bars. Default is 12.
    - slow (int): Slow in bars. Default is 26.
    - signal (int): Signal in bars. Default is 9.
    - volume_length (int): Volume length in bars. Default is 14.
    - w_atr (float): W atr coefficient. Default is 1.0.
    - w_macd (float): W macd coefficient. Default is 1.0.
    - w_rsi (float): W rsi coefficient. Default is 1.0.
    - w_volume (float): W volume coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fear_greed.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fear_greed:
        Use fear_greed as the Fear Greed Oscillator output. Compare consecutive valid
        observations on the original candle index.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fear_greed']
    df[columns] = bta.fear_greed_oscillator(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.fear_greed_oscillator(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.fear_greed_oscillator(df['high'], df['low'], df['close'], df['volume'])
    feature = result['fear_greed']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fear_greed_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fear_greed_oscillator)


if __name__ == "__main__":
    test()
