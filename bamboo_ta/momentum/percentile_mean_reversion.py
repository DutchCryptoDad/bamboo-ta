"""Bamboo TA calculations for percentile mean reversion."""

# -*- coding: utf-8 -*-
# percentile_mean_reversion.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def percentile_mean_reversion(
    close: pd.Series,
    *,
    reference: pd.Series | None = None,
    percentile_window: int = 1000,
    percentile_level: int = 99,
    momentum_lookback: int = 15,
    smoothing_type: str = "ema",
    smoothing_period: int = 10,
    threshold: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Percentile Mean Reversion Oscillator."""

    # Normalize parameters
    smoothing_type = (smoothing_type or "ema").lower()
    percentile_level = max(1, min(int(percentile_level), 99))
    percentile_window = max(int(percentile_window), 1)
    momentum_lookback = max(int(momentum_lookback), 1)
    smoothing_period = max(int(smoothing_period), 1)
    offset = get_offset(offset)

    max_window = max(percentile_window, momentum_lookback, smoothing_period, 100)
    close = verify_series(close, max_window)
    if close is None:
        return None

    # Use reference if provided, otherwise use close price
    if reference is not None:
        ref = verify_series(reference, max_window)
        if ref is None:
            ref = close
    else:
        ref = close

    # Step 1: Calculate deviation from reference
    deviation = close - ref

    # Step 2: Normalize by percentile (the key innovation)
    window_size = min(percentile_window, len(deviation))
    percentile_value = deviation.rolling(window=window_size, min_periods=1).quantile(
        percentile_level / 100.0
    )

    # Avoid division by zero
    percentile_value = percentile_value.replace(0, np.nan)
    normalized_deviation = deviation / percentile_value

    # Step 3: Calculate momentum (rate of change)
    momentum = normalized_deviation.diff(momentum_lookback)

    # Step 4: Smooth the momentum
    if smoothing_type == "ema":
        oscillator = momentum.ewm(span=smoothing_period, adjust=False).mean()
    elif smoothing_type == "sma":
        oscillator = momentum.rolling(window=smoothing_period).mean()
    elif smoothing_type == "hull":
        # Hull Moving Average
        def hull_ma(series: pd.Series, period: int) -> pd.Series:
            half_period = max(int(period / 2), 1)
            sqrt_period = max(int(np.sqrt(period)), 1)

            def wma(x):
                weights = np.arange(1, len(x) + 1, dtype=float)
                return np.dot(x, weights) / weights.sum()

            wma_half = series.rolling(window=half_period).apply(wma, raw=True)
            wma_full = series.rolling(window=period).apply(wma, raw=True)
            h_series = 2 * wma_half - wma_full
            return h_series.rolling(window=sqrt_period).apply(wma, raw=True)

        oscillator = hull_ma(momentum, smoothing_period)
    else:
        raise ValueError(f"Unsupported smoothing type: {smoothing_type}")

    # Generate signals based on threshold
    signal_buy = (oscillator < -threshold) & (oscillator.shift(1) >= -threshold)
    signal_sell = (oscillator > threshold) & (oscillator.shift(1) <= threshold)

    # Extreme levels
    extreme_oversold = oscillator < -1.0
    extreme_overbought = oscillator > 1.0

    columns = {
        "oscillator": oscillator,
        "signal_buy": signal_buy,
        "signal_sell": signal_sell,
        "extreme_oversold": extreme_oversold,
        "extreme_overbought": extreme_overbought,
    }

    ordered_cols = [
        "oscillator",
        "signal_buy",
        "signal_sell",
        "extreme_oversold",
        "extreme_overbought",
    ]

    result = pd.DataFrame({col: columns[col] for col in ordered_cols}, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


percentile_mean_reversion.__doc__ = """
Name:
    Percentile Mean Reversion Oscillator

Description:
    An adaptive oscillator that identifies mean reversion opportunities using
        percentile normalization. The indicator measures how far price has deviated
        from a reference level (typically close price or a moving average) and
        normalizes this deviation by the 99th percentile of historical deviations.
        This creates a scale-independent oscillator that adapts to market conditions
        and volatility. It naturally oscillates around zero, making it ideal for
        mean reversion strategies.

        Key Features:
        - Percentile-normalized for scale independence
        - Adapts automatically to volatility
        - Oscillates around zero (mean-reverting)
        - Multiple smoothing options (EMA, SMA, Hull MA)
        - Clear overbought/oversold levels
        - Works on any timeframe and asset class
        Interpretation:
        - oscillator: Deviation from reference (-1 to 1 typical range)
        - signal_buy: Crossover below -threshold (oversold condition)
        - signal_sell: Crossover above +threshold (overbought condition)
        - extreme_oversold: Below -1.0 (strong mean reversion signal)
        - extreme_overbought: Above +1.0 (strong mean reversion signal)

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.percentile_mean_reversion. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    smoothing_type = (smoothing_type or 'ema').lower()
    percentile_level = max(1, min(int(percentile_level), 99))
    percentile_window = max(int(percentile_window), 1)
    momentum_lookback = max(int(momentum_lookback), 1)
    smoothing_period = max(int(smoothing_period), 1)
    max_window = max(percentile_window, momentum_lookback, smoothing_period, 100)
    deviation = close - ref
    window_size = min(percentile_window, len(deviation))

Availability:
    Leading missing rows on the default reference input: 1200
    (oscillator); 0 (signal_buy, signal_sell, extreme_oversold, extreme_overbought).

Interpretation:
    Read oscillator alongside signal_buy on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - reference (pandas.Series | None): Optional aligned input for reference. Default is None.
    - percentile_window (int): Used in max(int(percentile_window), 1). Default is 1000.
    - percentile_level (int): Used in percentile_level / 100.0. Default is 99.
    - momentum_lookback (int): Used in max(int(momentum_lookback), 1). Default is 15.
    - smoothing_type (str): Used in smoothing_type == 'ema'. Default is 'ema'.
    - smoothing_period (int): SMOOTHING window in bars. Default is 10.
    - threshold (float): Boundary for the condition. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``oscillator``, ``signal_buy``, ``signal_sell``, ``extreme_oversold``, ``extreme_overbought``.

Column meaning + practical usage:
    oscillator:
        oscillator (Percentile Mean Reversion Oscillator). Access this field with
        result['oscillator'].
    signal_buy:
        Calculation in local variables: (oscillator < -threshold) & (oscillator.shift(1) >=
        -threshold)
    signal_sell:
        Calculation in local variables: (oscillator > threshold) & (oscillator.shift(1) <=
        threshold)
    extreme_oversold:
        Lower extreme condition. Check transitions into and out of the zone.
    extreme_overbought:
        Upper extreme condition. Check transitions into and out of the zone.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['oscillator', 'signal_buy', 'signal_sell', 'extreme_oversold', 'extreme_overbought']
    df[columns] = bta.percentile_mean_reversion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.percentile_mean_reversion(df['close'])
    df['custom_oscillator'] = result['oscillator']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentile_mean_reversion(df['close']).add_prefix('percentile_mean_reversion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentile_mean_reversion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: select rows where signal_buy is active
    signals = df.loc[df['signal_buy'].fillna(False)]

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percentile_mean_reversion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Percentile-based normalization: Statistical signal processing
        - Mean reversion theory: Financial mathematics
        - Hull Moving Average: https://en.wikipedia.org/wiki/Hull_moving_average
"""


def test():
    """Test function for percentile_mean_reversion indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["percentile_mean_reversion"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
