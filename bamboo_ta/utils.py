"""
Shared Utility Functions for Bamboo-TA Indicators

This module provides common utility functions used across all indicators to eliminate
code duplication. All indicators now depend on these utilities instead of each
implementing their own versions of ATR, EMA, SMA, validation, etc.

Functions:
    - verify_series: Validate Series input
    - get_offset: Handle offset parameter
    - calculate_ema: Exponential Moving Average
    - calculate_sma: Simple Moving Average
    - calculate_atr: Average True Range
    - calculate_stdev: Standard Deviation (Pine Script compatible)
    - generate_column_name: Generate standardized column names
"""

import pandas as pd
import numpy as np
from typing import Iterable, Union


def verify_series(series: pd.Series, length: int) -> pd.Series | None:
    """
    Validate input Series and return None if invalid.

    This is the standard validation function used by all refactored indicators.
    If the Series is invalid (None, too short, wrong type), returns None.

    Args:
        series (pd.Series): Input pandas Series to validate
        length (int): Minimum length required for the indicator calculation

    Returns:
        pd.Series | None: Validated Series, or None if invalid

    Examples:
        close = verify_series(close, length=14)
        if close is None:
            return  # Insufficient data, exit gracefully
    """
    if series is None:
        return None

    if not isinstance(series, pd.Series):
        try:
            series = pd.Series(series)
        except (ValueError, TypeError):
            return None

    if len(series) < length:
        return None

    # Drop NaN values at the beginning if needed
    # Keep NaN values in the middle and end for calculations
    series = series.copy()

    return series


def get_offset(offset: Union[int, None]) -> int:
    """
    Handle optional offset parameter validation and default.

    The offset parameter shifts the indicator results by N periods (forward or backward).
    This function validates and provides a default value.

    Args:
        offset (int | None): Number of periods to shift result
            - None or 0: No shift (default)
            - Positive N: Delay the result by N periods.
            - Negative N: Move future values into earlier rows.

    Returns:
        int: Validated offset value (default 0 if None)

    Examples:
        offset = get_offset(None)     # Returns 0
        offset = get_offset(1)        # Returns 1
        offset = get_offset(-2)       # Returns -2
    """
    if offset is None:
        return 0

    try:
        return int(offset)
    except (ValueError, TypeError):
        return 0


def calculate_ema(series: pd.Series, span: int) -> pd.Series:
    """
    Calculate Exponential Moving Average (EMA).

    Uses the standard pandas ewm() function with adjust=False,
    which matches traditional EMA behavior.

    Args:
        series (pd.Series): Input price series
        span (int): EMA span/period (related to alpha = 2/(span+1))

    Returns:
        pd.Series: EMA values

    Examples:
        close = pd.Series([100, 102, 101, 105, 108])
        ema_12 = calculate_ema(close, span=12)
    """
    if series is None or len(series) == 0:
        return pd.Series(dtype=float)

    return series.ewm(span=span, adjust=False).mean()


def calculate_sma(series: pd.Series, window: int) -> pd.Series:
    """
    Calculate Simple Moving Average (SMA).

    Standard arithmetic mean of prices over the specified window.

    Args:
        series (pd.Series): Input price series
        window (int): SMA window/period

    Returns:
        pd.Series: SMA values

    Examples:
        close = pd.Series([100, 102, 101, 105, 108])
        sma_20 = calculate_sma(close, window=20)
    """
    if series is None or len(series) == 0:
        return pd.Series(dtype=float)

    return series.rolling(window=window).mean()


def calculate_smma(series: pd.Series, length: int) -> pd.Series:
    """
    Calculate Smoothed Moving Average (SMMA/RMA) with SMA seeding.
    """
    if series is None or len(series) == 0:
        return pd.Series(dtype=float)

    result = pd.Series([float("nan")] * len(series), index=series.index, dtype=float)
    if len(series) < length:
        return result

    smma_value = series.iloc[:length].mean()
    result.iloc[length - 1] = smma_value

    for idx in range(length, len(series)):
        smma_value = (smma_value * (length - 1) + series.iloc[idx]) / length
        result.iloc[idx] = smma_value

    return result


def calculate_rma(series: pd.Series, length: int) -> pd.Series:
    """
    Calculate Wilder's Moving Average (RMA) - also known as SMMA or Wilder's Smoothing.

    Wilder's Moving Average formula:
        alpha = 1 / length
        RMA[0] = first value
        RMA[t] = alpha × Price[t] + (1 - alpha) × RMA[t-1]

    This is mathematically equivalent to an EMA with alpha = 1/length, which is achieved
    by using .ewm(alpha=alpha, adjust=False, min_periods=length).

    Args:
        series (pd.Series): Input price series
        length (int): RMA period (determines alpha = 1/length)

    Returns:
        pd.Series: RMA values with proper warm-up NaNs

    Examples:
        close = pd.Series([100, 102, 101, 105, 108])
        rma_14 = calculate_rma(close, length=14)

    References:
        J. Welles Wilder Jr., "New Concepts in Technical Trading Systems" (1978)
    """
    if series is None or len(series) == 0:
        return pd.Series(dtype=float)

    # Calculate alpha for Wilder's smoothing
    alpha = 1.0 / length if length > 0 else 0.5

    # min_periods=length ensures proper warm-up period
    return series.ewm(alpha=alpha, adjust=False, min_periods=length).mean()


def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series,
                  length: int = 14) -> pd.Series:
    """
    Calculate Average True Range (ATR).

    ATR measures volatility using the True Range over a specified period.
    True Range = max(high - low, abs(high - prev_close), abs(low - prev_close))

    Args:
        high (pd.Series): High prices
        low (pd.Series): Low prices
        close (pd.Series): Close prices
        length (int): ATR period (default: 14)

    Returns:
        pd.Series: ATR values

    Examples:
        df = pd.DataFrame({'high': [...], 'low': [...], 'close': [...]})
        atr_14 = calculate_atr(df['high'], df['low'], df['close'], length=14)
    """
    # Validate inputs
    if high is None or low is None or close is None:
        return pd.Series(dtype=float)

    # Calculate True Range
    high_low = high - low
    high_close = np.abs(high - close.shift())
    low_close = np.abs(low - close.shift())

    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

    # Calculate ATR as SMA of True Range
    atr = true_range.rolling(window=length).mean()

    return atr


def calculate_stdev(series: pd.Series, window: int, ddof: int = 0) -> pd.Series:
    """
    Calculate Standard Deviation with Pine Script compatibility.

    IMPORTANT: This uses ddof=0 (population standard deviation / biased estimation)
    to match Pine Script's ta.stdev() behavior. Pandas default is ddof=1 (unbiased).

    Pine Script uses biased estimation (population stdev).
    This is critical for indicators like Bollinger Bands to match TV output.

    Args:
        series (pd.Series): Input price series
        window (int): Window/period for standard deviation
        ddof (int): Degrees of freedom (default: 0 for Pine Script compatibility)

    Returns:
        pd.Series: Standard deviation values

    Examples:
        close = pd.Series([100, 102, 101, 105, 108])
        stdev_20 = calculate_stdev(close, window=20, ddof=0)  # Matches Pine Script
    """
    if series is None or len(series) == 0:
        return pd.Series(dtype=float)

    return series.rolling(window=window).std(ddof=ddof)


def generate_column_name(base_name: str, **params) -> str:
    """
    Generate standardized column names with parameters.

    Column names include all relevant parameters to make them self-documenting.
    This matches pandas-ta naming convention.

    Args:
        base_name (str): Base indicator name (uppercase)
        **params: Parameter name-value pairs

    Returns:
        str: Formatted column name

    Examples:
        generate_column_name("RSI", length=14)
        # Returns: "RSI_14"

        generate_column_name("MACD", fast=12, slow=26, signal=9)
        # Returns: "MACD_12_26_9"

        generate_column_name("BBANDS", length=20, std=2.0)
        # Returns: "BBANDS_20_2.0"

        generate_column_name("STOCH", k=14, d=3, smooth_k=3)
        # Returns: "STOCH_14_3_3"
    """
    if not params:
        return base_name

    # Filter out kwargs that are not parameters
    filter_keys = {'offset', 'fillna', 'fill_method', 'append'}
    param_pairs = {k: v for k, v in params.items() if k not in filter_keys}

    if not param_pairs:
        return base_name

    # Format parameter values
    param_values = []
    for key in sorted(param_pairs.keys()):  # Sort for consistency
        value = param_pairs[key]
        if isinstance(value, float):
            # Format floats, removing unnecessary decimals
            if value == int(value):
                param_values.append(str(int(value)))
            else:
                param_values.append(str(value))
        else:
            param_values.append(str(value))

    param_string = "_".join(param_values)
    return f"{base_name}_{param_string}"


def apply_offset_and_fill(series: pd.Series, offset: int = 0,
                         fillna: Union[float, str, None] = None) -> pd.Series:
    """
    Apply offset shifting and NaN filling to indicator results.

    Standard post-processing applied to all indicator results.

    Args:
        series (pd.Series): Indicator result Series
        offset (int): Number of periods to shift (default: 0)
        fillna (float | str | None): NaN fill method:
            - None: Keep NaN (default)
            - float: Fill with specific value
            - 'ffill': Forward fill
            - 'bfill': Backward fill

    Returns:
        pd.Series: Processed Series with offset and fills applied

    Examples:
        result = calculate_rsi(close, length=14)
        result = apply_offset_and_fill(result, offset=1, fillna=None)
    """
    if series is None:
        return None

    result = series.copy()

    # Apply offset
    if offset != 0:
        result = result.shift(offset)

    # Fill NaN values
    if fillna is not None:
        if isinstance(fillna, str):
            if fillna == 'ffill':
                result = result.ffill()
            elif fillna == 'bfill':
                result = result.bfill()
        else:
            result = result.fillna(float(fillna))

    return result


def resolve_fillna(
    fillna: Union[bool, float, str, None],
    *,
    numeric_default: float = 0.0,
    string_default: str = "",
    use_string: bool = False,
) -> Union[float, str, None]:
    """
    Normalize fillna inputs so indicators can support pandas-ta style options.

    Args:
        fillna (bool | float | str | None): User-provided fillna argument.
            - True: Fill with numeric_default/string_default depending on dtype.
            - False/None: No fill.
            - float/int: fill with value.
            - str: interpreted as pandas fill method ('ffill', 'bfill') or literal.
        numeric_default (float): Value used when fillna is True for numeric columns.
        string_default (str): Value used when fillna is True for string columns.

    Returns:
        float | str | None: Normalized fill directive suitable for apply_offset_and_fill.
    """
    if isinstance(fillna, bool):
        if not fillna:
            return None
        return string_default if use_string else numeric_default

    return fillna


def _legacy_oscillator_result(series: pd.Series, offset: int, fillna) -> pd.Series:
    """Preserve historical two-stage options only for callers omitting lookahead.

    Explicit policies request raw output from the four affected oscillators
    and postprocess once. The historical False and string cases used a
    literal first fill, then a different directive for newly shifted rows.
    """
    if not offset and fillna is None:
        return series
    if fillna is None or type(fillna) in (float, int):
        return apply_offset_and_fill(series, 2 * offset, fillna)
    if offset:
        series = series.shift(offset)
    series = series.fillna(fillna)
    return apply_offset_and_fill(series, offset, resolve_fillna(fillna))


def finalize_dataframe(
    frame: pd.DataFrame,
    *,
    offset: int = 0,
    fillna: Union[bool, float, str, None] = None,
    string_columns: Iterable[str] | None = None,
) -> pd.DataFrame:
    """
    Apply offset/fill handling across all columns of a DataFrame result.

    Args:
        frame (pd.DataFrame): Result DataFrame to normalize.
        offset (int): Period shift applied to every column.
        fillna (bool | float | str | None): Fill directive shared across columns.
        string_columns (Iterable[str] | None): Columns that should use string defaults
            when fillna is True. When None, object dtype columns are treated as strings.

    Returns:
        pd.DataFrame: Processed DataFrame.
    """
    string_cols = set(string_columns or [])
    result_data = {}

    for column in frame.columns:
        series = frame[column]
        treat_as_string = column in string_cols or series.dtype == object
        fill_value = resolve_fillna(fillna, use_string=treat_as_string)
        result_data[column] = apply_offset_and_fill(
            series, offset=offset, fillna=fill_value
        )

    return pd.DataFrame(result_data, index=frame.index)


def get_column(df: pd.DataFrame, column_name: str) -> pd.Series | None:
    """
    Safely retrieve a column from DataFrame.

    Used by DataFrame extension methods to extract Series from DataFrames.

    Args:
        df (pd.DataFrame): Source DataFrame
        column_name (str): Column to retrieve

    Returns:
        pd.Series | None: Column as Series, or None if not found

    Examples:
        close = get_column(df, 'close')
        if close is None:
            # Handle missing column
    """
    if df is None or not isinstance(df, pd.DataFrame):
        return None

    if column_name not in df.columns:
        return None

    return df[column_name].copy()


def safe_round(value: float | pd.Series, decimals: int = 9) -> float | pd.Series:
    """
    Round values with precision matching Pine Script behavior.

    Pine Script has internal precision of 1e-16, but comparison operators
    automatically round to 9 decimal places. This function applies that rounding.

    CRITICAL: Use this for iterative calculations that accumulate floating-point errors.

    Args:
        value (float | pd.Series): Value or Series to round
        decimals (int): Number of decimal places (default: 9 for Pine Script)

    Returns:
        float | pd.Series: Rounded value

    Examples:
        # For iterative calculations
        smooth_value = safe_round((1 - alpha) * prev_value + alpha * current_value)

        # For Series
        result = safe_round(result_series, decimals=9)
    """
    return round(value, decimals) if isinstance(value, float) else value.round(decimals)


def crossover(series1: pd.Series, series2: pd.Series) -> pd.Series:
    """
    Detect crossover (series1 > series2 AND series1[prev] <= series2[prev]).

    Returns True only on the exact bar where crossover occurs.
    Matches Pine Script's ta.crossover() behavior.

    Args:
        series1: First series
        series2: Second series

    Returns:
        pd.Series: Boolean Series indicating crossover points

    Examples:
        df['rsi_overbought'] = crossover(pd.Series(70), df['rsi'])
    """
    current_over = series1 > series2
    previous_under_or_equal = series1.shift(1) <= series2.shift(1)
    return current_over & previous_under_or_equal


def crossunder(series1: pd.Series, series2: pd.Series) -> pd.Series:
    """
    Detect crossunder (series1 < series2 AND series1[prev] >= series2[prev]).

    Returns True only on the exact bar where crossunder occurs.
    Matches Pine Script's ta.crossunder() behavior.

    Args:
        series1: First series
        series2: Second series

    Returns:
        pd.Series: Boolean Series indicating crossunder points

    Examples:
        df['rsi_oversold'] = crossunder(df['rsi'], pd.Series(30))
    """
    current_under = series1 < series2
    previous_over_or_equal = series1.shift(1) >= series2.shift(1)
    return current_under & previous_over_or_equal


# =============================================================================
# Backward Compatibility: Keep old module name accessible
# =============================================================================

__all__ = [
    'verify_series',
    'get_offset',
    'calculate_ema',
    'calculate_sma',
    'calculate_rma',
    'calculate_atr',
    'calculate_stdev',
    'generate_column_name',
    'apply_offset_and_fill',
    'finalize_dataframe',
    'resolve_fillna',
    'get_column',
    'safe_round',
    'crossover',
    'crossunder',
]
