"""Bamboo TA calculations for linear regression candles."""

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
    signal_type: str = "sma",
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

    # Match the scaled degree-one polyfit solve. The design is identical
    # for every window, but batching right-hand sides changes rounding.
    if length >= 2:
        design = np.vander(np.arange(length, dtype=float), 2)
        scale = np.sqrt((design * design).sum(axis=0))
        design /= scale
        rcond = length * np.finfo(float).eps

    def _linear_regression(series: pd.Series) -> pd.Series:
        if length < 2:
            return pd.Series(np.nan, index=series.index, name=series.name)

        def endpoint(values: np.ndarray) -> float:
            coefficients = np.linalg.lstsq(design, values, rcond=rcond)[0] / scale
            return coefficients[1] + coefficients[0] * (length - 1)

        return series.rolling(length).apply(endpoint, raw=True)

    lrc_open = _linear_regression(open_)
    lrc_high = _linear_regression(high)
    lrc_low = _linear_regression(low)
    lrc_close = _linear_regression(close)

    # Calculate signal line
    if signal_type.lower() == "ema":
        lrc_signal = lrc_close.ewm(span=signal_length, adjust=False).mean()
    else:
        lrc_signal = lrc_close.rolling(window=signal_length).mean()

    columns = {
        "lrc_open": lrc_open,
        "lrc_high": lrc_high,
        "lrc_low": lrc_low,
        "lrc_close": lrc_close,
        "lrc_signal": lrc_signal,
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

Sources:
    Bamboo TA implementation in bamboo_ta.candles.linear_regression_candles. See Description
    and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 10
    (lrc_open, lrc_high, lrc_low, lrc_close); 20 (lrc_signal).

Interpretation:
    Read lrc_open alongside lrc_high on the same row. The individual fields are described
    below.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 11.
    - signal_length (int): SIGNAL window in bars. Default is 11.
    - signal_type (str): Used in signal_type.lower(). Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``lrc_open``, ``lrc_high``, ``lrc_low``, ``lrc_close``, ``lrc_signal``.

Column meaning + practical usage:
    lrc_open:
        Calculation in local variables: _linear_regression(open_)
    lrc_high:
        Calculation in local variables: _linear_regression(high)
    lrc_low:
        Calculation in local variables: _linear_regression(low)
    lrc_close:
        Calculation in local variables: _linear_regression(close)
    lrc_signal:
        lrc signal (Linear Regression Candles). Access this field with result['lrc_signal'].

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

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("linear_regression_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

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
        test_indicator(globals()["linear_regression_candles"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
