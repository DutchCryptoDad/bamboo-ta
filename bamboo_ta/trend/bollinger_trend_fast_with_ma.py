"""Bamboo TA calculations for bollinger trend fast with ma."""

# -*- coding: utf-8 -*-
# bollinger_trend_fast_with_ma.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _weighted_moving_average(series: pd.Series, length: int) -> pd.Series:
    weights = np.arange(1, length + 1, dtype=float)
    divisor = weights.sum()
    return series.rolling(window=length).apply(
        lambda values: np.dot(values, weights[: len(values)]) / divisor,
        raw=True,
    )


def _least_squares_moving_average(series: pd.Series, length: int) -> pd.Series:
    idx = np.arange(length, dtype=float)

    def _lsma(values: np.ndarray) -> float:
        slope, intercept = np.polyfit(idx[: len(values)], values, 1)
        return intercept + slope * (len(values) - 1)

    return series.rolling(window=length).apply(_lsma, raw=True)


def _hull_moving_average(series: pd.Series, length: int) -> pd.Series:
    half_length = max(int(length / 2), 1)
    sqrt_length = max(int(np.sqrt(length)), 1)

    weights_half = np.arange(1, half_length + 1, dtype=float)
    weights_full = np.arange(1, length + 1, dtype=float)

    wma_half = series.rolling(window=half_length, min_periods=1).apply(
        lambda values: (
            np.dot(values, weights_half[: len(values)]) / weights_half[: len(values)].sum()
        ),
        raw=True,
    )
    wma_full = series.rolling(window=length, min_periods=1).apply(
        lambda values: (
            np.dot(values, weights_full[: len(values)]) / weights_full[: len(values)].sum()
        ),
        raw=True,
    )

    h = 2 * wma_half - wma_full
    weights_sqrt = np.arange(1, sqrt_length + 1, dtype=float)

    result = pd.Series(np.nan, index=series.index)
    for idx in range(sqrt_length - 1, len(series)):
        window = h.iloc[idx - sqrt_length + 1 : idx + 1].values
        result.iloc[idx] = np.dot(window, weights_sqrt) / weights_sqrt.sum()
    return result


def _compute_ma(series: pd.Series, ma_type: str, length: int) -> pd.Series:
    ma_type = ma_type.upper()
    if ma_type == "SMA":
        return series.rolling(window=length).mean()
    if ma_type == "EMA":
        return series.ewm(span=length, adjust=False).mean()
    if ma_type == "WMA":
        return _weighted_moving_average(series, length)
    if ma_type == "LSMA":
        return _least_squares_moving_average(series, length)
    if ma_type == "HMA":
        return _hull_moving_average(series, length)
    raise ValueError(f"Unsupported moving average type: {ma_type}")


def bollinger_trend_fast_with_ma(
    close: pd.Series,
    short_length: int = 10,
    long_length: int = 50,
    short_stddev: float = 1.0,
    long_stddev: float = 2.0,
    ma_type: str = "SMA",
    ma_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Bollinger Trend Indicator with Selectable Moving Average."""
    short_length = max(int(short_length), 1)
    long_length = max(int(long_length), 1)
    ma_length = max(int(ma_length), 1)
    min_period = max(short_length, long_length, ma_length)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()
    short_middle = close.rolling(window=short_length).mean()
    short_std = close.rolling(window=short_length).std()
    short_upper = short_middle + short_std * short_stddev
    short_lower = short_middle - short_std * short_stddev

    long_middle = close.rolling(window=long_length).mean()
    long_std = close.rolling(window=long_length).std()
    long_upper = long_middle + long_std * long_stddev
    long_lower = long_middle - long_std * long_stddev

    bbtrend = (
        (np.abs(short_lower - long_lower) - np.abs(short_upper - long_upper)) / short_middle * 100
    )

    ma_series = _compute_ma(bbtrend, ma_type, ma_length)

    columns = {
        "bbtrend": bbtrend,
        "bbtrend_ma": ma_series,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


bollinger_trend_fast_with_ma.__doc__ = """
Name:
    Bollinger Trend Indicator with Selectable Moving Average

Description:
    This function calculates a more responsive Bollinger Trend (BBTrend) and applies a
        selected moving average to the BBTrend.

        https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/

Sources:
    Bamboo TA implementation in bamboo_ta.trend.bollinger_trend_fast_with_ma. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    short_length = max(int(short_length), 1)
    long_length = max(int(long_length), 1)
    ma_length = max(int(ma_length), 1)
    min_period = max(short_length, long_length, ma_length)
    short_middle = close.rolling(window=short_length).mean()
    short_std = close.rolling(window=short_length).std()
    short_upper = short_middle + short_std * short_stddev
    short_lower = short_middle - short_std * short_stddev

Availability:
    Leading missing rows on the default reference input: 49
    (bbtrend); 62 (bbtrend_ma).

Interpretation:
    Read bbtrend alongside bbtrend_ma on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - short_length (int): SHORT window in bars. Default is 10.
    - long_length (int): LONG window in bars. Default is 50.
    - short_stddev (float): Used in short_std * short_stddev. Default is 1.0.
    - long_stddev (float): Used in long_std * long_stddev. Default is 2.0.
    - ma_type (str): Type of moving average used for smoothing. Default is 'SMA'.
    - ma_length (int): MA window in bars. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bbtrend``, ``bbtrend_ma``.

Column meaning + practical usage:
    bbtrend:
        Calculation in local variables: (np.abs(short_lower - long_lower) - np.abs(short_upper -
        long_upper)) / short_middle * 100
    bbtrend_ma:
        Calculation in local variables: _compute_ma(bbtrend, ma_type, ma_length)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bbtrend', 'bbtrend_ma']
    df[columns] = bta.bollinger_trend_fast_with_ma(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bollinger_trend_fast_with_ma(df['close'])
    df['custom_bbtrend'] = result['bbtrend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bollinger_trend_fast_with_ma(df['close']).add_prefix('bollinger_trend_fast_with_ma_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bollinger_trend_fast_with_ma()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'bbtrend']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bollinger_trend_fast_with_ma", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/UtMK7hNw-Bollinger-Trend/
"""


def test():
    """
    Test function for the bollinger_trend_fast_with_ma indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bollinger_trend_fast_with_ma indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["bollinger_trend_fast_with_ma"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
