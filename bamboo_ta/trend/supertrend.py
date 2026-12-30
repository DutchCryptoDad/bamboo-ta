"""Supertrend indicator (Series-first API)."""

import numpy as np
import pandas as pd
from bamboo_ta._wilder import seeded_rma

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _wma(series: pd.Series, length: int) -> pd.Series:
    """Weighted moving average helper used for ATR smoothing."""
    weights = np.arange(1, length + 1, dtype=float)
    weight_sum = weights.sum()

    def _apply(values: np.ndarray) -> float:
        return float(np.dot(values, weights) / weight_sum)

    return series.rolling(window=length).apply(_apply, raw=True)


def _atr(true_range: pd.Series, length: int, mamode: str) -> pd.Series:
    mamode = mamode.lower()
    if mamode == "sma":
        return true_range.rolling(window=length).mean()
    if mamode == "ema":
        return true_range.ewm(span=length, adjust=False).mean()
    if mamode == "rma":
        alpha = 1.0 / length
        return true_range.ewm(alpha=alpha, adjust=False).mean()
    if mamode == "wma":
        return _wma(true_range, length)
    raise ValueError("atr_mamode must be one of: 'sma', 'ema', 'rma', 'wma'")


def supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    length: int = 7,
    atr_length: int | None = None,
    multiplier: float = 3.0,
    atr_mamode: str = "rma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
    tradingview: bool = False,
) -> pd.DataFrame:
    """Supertrend."""
    length = int(length)
    atr_length = int(atr_length) if atr_length is not None else length
    if length <= 0 or atr_length <= 0:
        raise ValueError("length and atr_length must be positive integers")
    if multiplier <= 0:
        raise ValueError("multiplier must be positive")

    required = max(length, atr_length) + 1
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)

    if high is None or low is None or close is None:
        return None

    offset = get_offset(offset)

    hl2 = (high + low) / 2
    prev_close = close.shift()
    true_range = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)

    if tradingview and atr_mamode.lower() != "rma":
        raise ValueError("tradingview requires atr_mamode='rma'")
    atr_values = (
        seeded_rma(true_range, atr_length)
        if tradingview
        else _atr(true_range, atr_length, atr_mamode)
    )
    matr = multiplier * atr_values

    upper_band = hl2 + matr
    lower_band = hl2 - matr

    upper_values = upper_band.to_numpy(dtype=float, copy=True)
    lower_values = lower_band.to_numpy(dtype=float, copy=True)
    close_values = close.to_numpy(dtype=float, copy=False)

    length_data = len(close_values)
    direction_values = np.ones(length_data, dtype=float)
    trend_values = np.full(length_data, np.nan, dtype=float)
    long_values = np.full(length_data, np.nan, dtype=float)
    short_values = np.full(length_data, np.nan, dtype=float)

    current_direction = -1.0 if tradingview else 1.0
    start = atr_length - 1 if tradingview else 1
    for i in range(start, length_data):
        if tradingview:
            # Carry both bands independently, then compare to the current band.
            if i > start:
                if close_values[i - 1] <= upper_values[i - 1]:
                    upper_values[i] = min(upper_values[i], upper_values[i - 1])
                if close_values[i - 1] >= lower_values[i - 1]:
                    lower_values[i] = max(lower_values[i], lower_values[i - 1])
                if trend_values[i - 1] == upper_values[i - 1]:
                    current_direction = 1.0 if close_values[i] > upper_values[i] else -1.0
                else:
                    current_direction = -1.0 if close_values[i] < lower_values[i] else 1.0
        elif close_values[i] > upper_values[i - 1]:
            current_direction = 1.0
        elif close_values[i] < lower_values[i - 1]:
            current_direction = -1.0
        else:
            if current_direction > 0 and lower_values[i] < lower_values[i - 1]:
                lower_values[i] = lower_values[i - 1]
            if current_direction < 0 and upper_values[i] > upper_values[i - 1]:
                upper_values[i] = upper_values[i - 1]

        direction_values[i] = current_direction
        if current_direction > 0:
            trend_values[i] = long_values[i] = lower_values[i]
        else:
            trend_values[i] = short_values[i] = upper_values[i]

    warmup = start if tradingview else min(length, length_data)
    if warmup > 0:
        direction_values[:warmup] = np.nan

    props = f"_{length}_{multiplier}"
    index = close.index
    result = pd.DataFrame(
        {
            f"supertrend{props}": trend_values,
            f"supertrend_direction{props}": direction_values,
            f"supertrend_long{props}": long_values,
            f"supertrend_short{props}": short_values,
            f"supertrend_upper_band{props}": upper_values,
            f"supertrend_lower_band{props}": lower_values,
        },
        index=index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


supertrend.__doc__ = """
Name:
    Supertrend

Description:
    The Supertrend indicator is a trend-following indicator that uses the Average True Range (ATR)
        to calculate dynamic support and resistance levels. It provides clear buy and sell signals
        by flipping between bullish and bearish states when price breaks through the indicator bands.

Formula:
    1. HL2 = (High + Low) / 2
        2. ATR = Average True Range over atr_length periods
        3. Upper Band = HL2 + (multiplier × ATR)
        4. Lower Band = HL2 - (multiplier × ATR)
        5. Direction Logic:
        - Bullish (1): When close > previous upper band
        - Bearish (-1): When close < previous lower band
        - Otherwise: maintain previous direction
        6. Trend Line:
        - In bullish state: follows lower band
        - In bearish state: follows upper band
        Interpretation:
        - Trend Direction: Direction value indicates bullish (1) or bearish (-1) regime
        - Entry Signals: Direction flip from -1 to 1 suggests buy, 1 to -1 suggests sell
        - Stop Loss: Use the trend line as trailing stop loss level
        - Support/Resistance: Trend line acts as dynamic support in uptrends, resistance in downtrends
        - Volatility Adaptive: ATR-based bands automatically adjust to market volatility
        - Multiplier Sensitivity: Higher multiplier = wider bands = fewer signals but stronger trend confirmation
        The Supertrend is particularly effective in trending markets and can be used alone
        or combined with other indicators for confirmation.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.supertrend. See Description and More info for
    background and references.

Availability:
    Leading missing rows on the default reference input: 1
    (supertrend_7_3.0, supertrend_long_7_3.0); 7 (supertrend_direction_7_3.0); 1200
    (supertrend_short_7_3.0); 0 (supertrend_upper_band_7_3.0, supertrend_lower_band_7_3.0).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - tradingview (bool): Use SMA-seeded Wilder range and both trailing bands, starting down on the first full ATR. Positive direction means up. Default is False.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 7.
    - atr_length (int | None): Window for average true range in bars. Default is None.
    - multiplier (float): Scale factor for the calculated distance. Default is 3.0.
    - atr_mamode (str): Used in atr_mamode.lower(). Default is 'rma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``supertrend_7_3.0``, ``supertrend_direction_7_3.0``, ``supertrend_long_7_3.0``, ``supertrend_short_7_3.0``, ``supertrend_upper_band_7_3.0``, ``supertrend_lower_band_7_3.0``.

Column meaning + practical usage:
    supertrend_7_3.0:
        supertrend (Supertrend). Access this field with result['supertrend_7_3.0'].
    supertrend_direction_7_3.0:
        Direction state. Compare with the previous row to isolate transitions.
    supertrend_long_7_3.0:
        supertrend long (Supertrend). Access this field with result['supertrend_long_7_3.0'].
    supertrend_short_7_3.0:
        supertrend short (Supertrend). Access this field with result['supertrend_short_7_3.0'].
    supertrend_upper_band_7_3.0:
        supertrend upper band (Supertrend). Access this field with
        result['supertrend_upper_band_7_3.0'].
    supertrend_lower_band_7_3.0:
        supertrend lower band (Supertrend). Access this field with
        result['supertrend_lower_band_7_3.0'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['supertrend_7_3.0', 'supertrend_direction_7_3.0', 'supertrend_long_7_3.0', 'supertrend_short_7_3.0', 'supertrend_upper_band_7_3.0', 'supertrend_lower_band_7_3.0']
    df[columns] = bta.supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.supertrend(df['high'], df['low'], df['close'])
    df['custom_supertrend_7_3.0'] = result['supertrend_7_3.0']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.supertrend(df['high'], df['low'], df['close']).add_prefix('supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'supertrend_upper_band_7_3.0', 'supertrend_lower_band_7_3.0']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.supertrend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("supertrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Developed by Olivier Seban
        Popular trend-following indicator in trading systems
"""


def test():
    """Test function for the supertrend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["supertrend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
