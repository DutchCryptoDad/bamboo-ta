"""Bamboo TA calculations for ma streak."""

# -*- coding: utf-8 -*-
# ma_streak.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def ma_streak(
    close: pd.Series,
    length: int = 10,
    matype: int = 1,
    volume: pd.Series | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """MA Streak Indicator."""
    if length <= 0:
        raise ValueError("length must be positive.")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    if matype == 5:
        if volume is None:
            raise ValueError("volume series is required when matype=5 (VWMA).")
        volume = verify_series(volume, length)
        if volume is None:
            return None
    elif volume is not None:
        volume = verify_series(volume, length)

    def _sma(series: pd.Series, n: int) -> pd.Series:
        return series.rolling(window=n).mean()

    def _ema(series: pd.Series, n: int) -> pd.Series:
        return series.ewm(span=n, adjust=False).mean()

    def _wma(series: pd.Series, n: int) -> pd.Series:
        weights = np.arange(1, n + 1)
        return series.rolling(window=n).apply(
            lambda prices: np.dot(prices, weights) / weights.sum(), raw=True
        )

    def _vwma(price: pd.Series, vol: pd.Series, n: int) -> pd.Series:
        num = (price * vol).rolling(window=n).sum()
        den = vol.rolling(window=n).sum()
        return num / den

    def _hma(series: pd.Series, n: int) -> pd.Series:
        half = max(int(n / 2), 1)
        sqrt_len = max(int(np.sqrt(n)), 1)
        wma_half = _sma(series, half)
        wma_full = _sma(series, n)
        hull = 2 * wma_half - wma_full
        return hull.rolling(window=sqrt_len).mean()

    if matype == 1:
        avgval = _sma(close, length)
    elif matype == 2:
        avgval = _ema(close, length)
    elif matype == 3:
        avgval = _hma(close, length)
    elif matype == 4:
        avgval = _wma(close, length)
    elif matype == 5:
        avgval = _vwma(close, volume, length)
    else:
        raise ValueError("matype must be between 1 and 5.")

    avg_values = avgval.to_numpy()
    upcount = np.zeros(len(avg_values))
    dncount = np.zeros(len(avg_values))

    for i in range(1, len(avg_values)):
        if np.isnan(avg_values[i]) or np.isnan(avg_values[i - 1]):
            upcount[i] = 0
            dncount[i] = 0
            continue
        if avg_values[i] > avg_values[i - 1]:
            upcount[i] = upcount[i - 1] + 1
            dncount[i] = 0
        elif avg_values[i] < avg_values[i - 1]:
            dncount[i] = dncount[i - 1] - 1
            upcount[i] = 0
        else:
            upcount[i] = 0
            dncount[i] = 0

    streak = upcount + dncount
    name = f"MA_STREAK_{length}_{matype}"
    if prefix:
        name = f"{prefix}_{name}"

    result = pd.Series(streak, index=close.index, name=name)
    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


ma_streak.__doc__ = """
Name:
    MA Streak Indicator

Description:
    Counts consecutive bars that a chosen moving average has risen or fallen,
        returning positive values for up-streaks and negative values for down-streaks.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.ma_streak. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    weights = np.arange(1, n + 1)
    num = (price * vol).rolling(window=n).sum()
    den = vol.rolling(window=n).sum()
    half = max(int(n / 2), 1)
    sqrt_len = max(int(np.sqrt(n)), 1)
    wma_half = _sma(series, half)
    wma_full = _sma(series, n)
    hull = 2 * wma_half - wma_full

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in MA_STREAK_10_1 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - matype (int): Used in matype == 5. Default is 1.
    - volume (pandas.Series | None): Traded volume. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``MA_STREAK_10_1``.

Column meaning + practical usage:
    MA_STREAK_10_1:
        Track changes in MA_STREAK_10_1 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['MA_STREAK_10_1'] = bta.ma_streak(df['close'])

    # Method 2: Named result and custom column
    result = bta.ma_streak(df['close'])
    df['custom_ma_streak'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ma_streak(df['close']).rename('ma_streak_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ma_streak()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'MA_STREAK_10_1']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ma_streak", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the ma_streak indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ma_streak indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ma_streak"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
