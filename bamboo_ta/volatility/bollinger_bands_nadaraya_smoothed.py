# -*- coding: utf-8 -*-
# bollinger_bands_nadaraya_smoothed.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def bollinger_bands_nadaraya_smoothed(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    h: float = 6.0,
    short_period: int = 20,
    short_stdev: float = 3.0,
    med_period: int = 75,
    med_stdev: float = 4.0,
    long_period: int = 100,
    long_stdev: float = 4.25,
    n: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Bollinger Bands (Nadaraya Smoothed)."""
    min_period = max(short_period, med_period, long_period)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    tp = (high + low + close) / 3.0

    def gaussian_weight(x: int) -> float:
        return np.exp(-1 * (x * x) / (2 * (h * h)))

    def calculate_bollinger_bands(src: pd.Series, period: int, stdev_factor: float):
        sma = src.rolling(window=period, min_periods=period).mean()
        std = src.rolling(window=period, min_periods=period).std()
        upper = sma + (stdev_factor * std)
        lower = sma - (stdev_factor * std)
        return upper, lower

    weights = np.array([gaussian_weight(i) for i in range(n + 1)])
    weights_sum = np.sum(weights)
    normalized_weights = weights / weights_sum if weights_sum > 0 else weights


    def running_nadaraya_watson(src: pd.Series) -> pd.Series:
        values = src.to_numpy()
        result = np.full(len(values), np.nan)
        # Complete windows can share a reduction. Partial windows must
        # remove missing values before summation to preserve rounding.
        width = n + 1
        if width <= 0:
            return pd.Series(result, index=src.index)
        if width <= len(values):
            windows = np.lib.stride_tricks.sliding_window_view(values, width)
            step = max(1, 262144 // width)
            for start in range(0, len(windows), step):
                block = windows[start:start + step]
                full = ~np.isnan(block).any(axis=1)
                target = result[start + n:start + n + len(block)]
                target[full] = (block[full, ::-1] * normalized_weights).sum(axis=1)
        for i in np.flatnonzero(np.isnan(result) & ~np.isnan(values)):
            data = values[max(0, i - n):i + 1][::-1]
            valid = ~np.isnan(data)
            result[i] = np.sum(data[valid] * normalized_weights[:len(data)][valid])
        return pd.Series(result, index=src.index)

    bolu_first, bold_first = calculate_bollinger_bands(tp, short_period, short_stdev)
    bolu_second, bold_second = calculate_bollinger_bands(tp, med_period, short_stdev)
    bolu_third, bold_third = calculate_bollinger_bands(tp, long_period, med_stdev)
    bolu_fourth, bold_fourth = calculate_bollinger_bands(tp, long_period, long_stdev)

    smoothed_bolu_1 = running_nadaraya_watson(bolu_first)
    smoothed_bold_1 = running_nadaraya_watson(bold_first)
    smoothed_bolu_2 = running_nadaraya_watson(bolu_second)
    smoothed_bold_2 = running_nadaraya_watson(bold_second)
    smoothed_bolu_3 = running_nadaraya_watson(bolu_third)
    smoothed_bold_3 = running_nadaraya_watson(bold_third)
    smoothed_bolu_4 = running_nadaraya_watson(bolu_fourth)
    smoothed_bold_4 = running_nadaraya_watson(bold_fourth)

    result = pd.DataFrame(
        {
            "bb_upper_1": smoothed_bolu_1,
            "bb_lower_1": smoothed_bold_1,
            "bb_upper_2": smoothed_bolu_2,
            "bb_lower_2": smoothed_bold_2,
            "bb_upper_3": smoothed_bolu_3,
            "bb_lower_3": smoothed_bold_3,
            "bb_upper_4": smoothed_bolu_4,
            "bb_lower_4": smoothed_bold_4,
            "upper_band_break": (
                (close > smoothed_bolu_1)
                & (close.shift(1) <= smoothed_bolu_1.shift(1))
            ).astype(int),
            "lower_band_break": (
                (close < smoothed_bold_1)
                & (close.shift(1) >= smoothed_bold_1.shift(1))
            ).astype(int),
            "typical_price": tp,
        }
    )

    if prefix:
        result.columns = [f"{prefix}_{col}" for col in result.columns]

    return finalize_dataframe(result, offset=offset, fillna=fillna)


bollinger_bands_nadaraya_smoothed.__doc__ = """
Name:
    Bollinger Bands (Nadaraya Smoothed)

Description:
    This indicator implements Bollinger Bands with Nadaraya-Watson kernel smoothing.
        It creates multiple levels of Bollinger Bands using different periods and standard
        deviation multipliers, then applies Gaussian kernel smoothing to create smoother,
        less noisy band lines.
        The Nadaraya-Watson estimator is a non-parametric regression technique that uses
        a Gaussian kernel to weight nearby observations. This creates smoother bands that
        are less prone to whipsaws while maintaining responsiveness to price changes.
        The indicator provides four levels of bands:
        - Level 1: Short-term bands (default: 20 period, 3 std dev)
        - Level 2: Medium-term bands (default: 75 period, 3 std dev)
        - Level 3: Long-term bands (default: 100 period, 4 std dev)
        - Level 4: Extended bands (default: 100 period, 4.25 std dev)
        **Note on TradingView Differences:**
        The calculations in this Python implementation may produce slightly different
        values compared to the original TradingView Pine Script version due to differences
        in floating-point precision, rounding methods, and internal mathematical libraries
        between Python (NumPy/Pandas) and Pine Script. Additionally, the default lookback
        period has been reduced from 499 to 100 bars for improved performance, which may
        result in less smoothing compared to the TradingView version. For exact TradingView
        matching, use n=499, though this will significantly increase computation time.

        Based on Flux Charts' TradingView indicator
        https://www.tradingview.com/script/v/bollinger-bands-nadaraya-smoothed/
        Nadaraya-Watson Estimator:
        https://en.wikipedia.org/wiki/Kernel_regression

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - h (float): Controls the h calculation. Default is 6.0.
    - short_period (int): Controls the short period calculation. Default is 20.
    - short_stdev (float): Controls the short stdev calculation. Default is 3.0.
    - med_period (int): Controls the med period calculation. Default is 75.
    - med_stdev (float): Controls the med stdev calculation. Default is 4.0.
    - long_period (int): Controls the long period calculation. Default is 100.
    - long_stdev (float): Controls the long stdev calculation. Default is 4.25.
    - n (int): Controls the n calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_upper_1``, ``bb_lower_1``, ``bb_upper_2``, ``bb_lower_2``, ``bb_upper_3``, ``bb_lower_3``, ``bb_upper_4``, ``bb_lower_4``, ``upper_band_break``, ``lower_band_break``, ``typical_price``.

Column meaning + practical usage:
    bb_upper_1:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_1:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_2:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_2:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_3:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_3:
        Output component; interpret its level or state using the Description and Formula above.
    bb_upper_4:
        Output component; interpret its level or state using the Description and Formula above.
    bb_lower_4:
        Output component; interpret its level or state using the Description and Formula above.
    upper_band_break:
        Output component; interpret its level or state using the Description and Formula above.
    lower_band_break:
        Output component; interpret its level or state using the Description and Formula above.
    typical_price:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_upper_1', 'bb_lower_1', 'bb_upper_2', 'bb_lower_2', 'bb_upper_3', 'bb_lower_3', 'bb_upper_4', 'bb_lower_4', 'upper_band_break', 'lower_band_break', 'typical_price']
    df[columns] = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close'])
    df['custom_bb_upper_1'] = result['bb_upper_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_bands_nadaraya_smoothed(df['high'], df['low'], df['close']).add_prefix('bollinger_bands_nadaraya_smoothed_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'bb_upper_1', 'bb_lower_1']].dropna()

More info:
    https://www.tradingview.com/script/v/bollinger-bands-nadaraya-smoothed/
    https://en.wikipedia.org/wiki/Kernel_regression
"""

def test():
    """
    Test function for the bollinger_bands_nadaraya_smoothed indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bollinger_bands_nadaraya_smoothed indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['bollinger_bands_nadaraya_smoothed'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
