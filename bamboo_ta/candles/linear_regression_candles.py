# -*- coding: utf-8 -*-
# linear_regression_candles.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def linear_regression_candles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 11,
    signal_length: int = 11,
    signal_type: str = 'sma',
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Linear Regression Candles with optional signal line."""
    # Validate inputs
    open_ = verify_series(open_, length)
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if open_ is None or high is None or low is None or close is None:
        return None

    # Helper function for linear regression calculation
    def _linear_regression(series, window):
        """Calculate linear regression value at the end of window"""
        def lr_value(x):
            if len(x) < 2:
                return np.nan
            # Linear regression: y = a*x + b, return value at end of period
            coeffs = np.polyfit(np.arange(len(x)), x, 1)
            return coeffs[1] + coeffs[0] * (len(x) - 1)

        return series.rolling(window=window).apply(lr_value, raw=False)

    # Calculate linear regression for each OHLC value
    lrc_open = _linear_regression(open_, length)
    lrc_high = _linear_regression(high, length)
    lrc_low = _linear_regression(low, length)
    lrc_close = _linear_regression(close, length)

    # Calculate signal line
    if signal_type.lower() == 'ema':
        lrc_signal = lrc_close.ewm(span=signal_length, adjust=False).mean()
    else:
        lrc_signal = lrc_close.rolling(window=signal_length).mean()

    columns = {
        'lrc_open': lrc_open,
        'lrc_high': lrc_high,
        'lrc_low': lrc_low,
        'lrc_close': lrc_close,
        'lrc_signal': lrc_signal
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result



linear_regression_candles.__doc__ = """
Name:
    Linear Regression Candles

Description:
    Linear Regression Candles replace standard OHLC bars with values
        computed from a linear regression fit over a rolling lookback window.
        Each candle component (open, high, low, close) is smoothed by fitting
        a straight line to the raw prices and reading off the regression value
        at the current bar.  An optional signal line (SMA or EMA of lrc_close)
        provides crossover trigger signals.

        Key Features:
        - Reduces noise by fitting a regression line through each OHLC component
        - Smoothed candles make trend direction more visually clear
        - Signal line provides crossover entry/exit triggers
        - Warm-up period = regression `length` parameter

Formula:
    For each bar at position t, fit a linear regression over [t-length+1, t]
        for each price series and take the endpoint value as the LRC value.
        lrc_signal = SMA(lrc_close, signal_length) [or EMA if signal_type='ema']

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 11.
    - signal_length (int): Controls the signal length calculation. Default is 11.
    - signal_type (str): Controls the signal type calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrc_open``, ``lrc_high``, ``lrc_low``, ``lrc_close``, ``lrc_signal``.

Column meaning + practical usage:
    lrc_open:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_high:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_low:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_close:
        Output component; interpret its level or state using the Description and Formula above.
    lrc_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['lrc_open', 'lrc_high', 'lrc_low', 'lrc_close', 'lrc_signal']
    df[columns] = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close'])
    df['custom_lrc_open'] = result['lrc_open']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.linear_regression_candles(df['open'], df['high'], df['low'], df['close']).add_prefix('linear_regression_candles_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.linear_regression_candles()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'lrc_open']].dropna()

More info:
    https://www.investopedia.com/terms/l/linearregression.asp
"""

def test():
    """
    Test function for the linear_regression_candles indicator.

    This function uses the generic test_indicator function from bamboo_ta
    to test the linear_regression_candles indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['linear_regression_candles'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
