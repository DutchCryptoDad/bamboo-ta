"""Bamboo TA calculations for moving average convergence divergence."""

# -*- coding: utf-8 -*-
# moving_average_convergence_divergence.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def moving_average_convergence_divergence(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Moving Average Convergence Divergence (MACD)."""
    # Validate inputs (use slow as minimum period)
    min_period = max(fast, slow, signal)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate fast and slow EMAs using shared utility
    fast_ema = calculate_ema(close, span=fast)
    slow_ema = calculate_ema(close, span=slow)

    # Calculate MACD line
    macd_line = fast_ema - slow_ema

    # Calculate signal line (EMA of MACD)
    signal_line = calculate_ema(macd_line, span=signal)

    # Calculate histogram
    histogram = macd_line - signal_line

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame(
        {
            f"MACD_{fast}_{slow}_{signal}": macd_line,
            f"MACDs_{fast}_{slow}_{signal}": signal_line,
            f"MACDh_{fast}_{slow}_{signal}": histogram,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


# Alias for backward compatibility
macd = moving_average_convergence_divergence


moving_average_convergence_divergence.__doc__ = """
Name:
    Moving Average Convergence Divergence (MACD)

Description:
    MACD is a trend-following momentum indicator that shows the relationship
            between two moving averages of a security's price. The MACD is calculated
            by subtracting the long-term EMA from the short-term EMA. A signal line
            (EMA of MACD) is then plotted on top of the MACD line, which can act as
            a trigger for buy and sell signals.
            Components:
            - MACD Line: Difference between fast EMA and slow EMA
            - Signal Line: EMA of MACD line
            - Histogram: MACD line - Signal line
            Trading signals:
            - Bullish: MACD crosses above signal line
            - Bearish: MACD crosses below signal line
            - Divergence: Price makes new highs/lows but MACD doesn't

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.moving_average_convergence_divergence. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(fast, slow, signal)
    fast_ema = calculate_ema(close, span=fast)
    slow_ema = calculate_ema(close, span=slow)
    macd_line = fast_ema - slow_ema
    signal_line = calculate_ema(macd_line, span=signal)
    histogram = macd_line - signal_line

Availability:
    Leading missing rows on the default reference input: 0
    (MACD_12_26_9, MACDs_12_26_9, MACDh_12_26_9).

Interpretation:
    The histogram is positive when MACD exceeds its signal line. A zero crossing marks a
    change in their ordering.

Parameters:
    - close (pandas.Series): Closing prices.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``MACD_12_26_9``, ``MACDs_12_26_9``, ``MACDh_12_26_9``.

Column meaning + practical usage:
    MACD_12_26_9:
        Fast moving average minus slow moving average.
    MACDs_12_26_9:
        Smoothed MACD signal line.
    MACDh_12_26_9:
        MACD minus its signal line.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['MACD_12_26_9', 'MACDs_12_26_9', 'MACDh_12_26_9']
    df[columns] = bta.moving_average_convergence_divergence(df['close'])

    # Method 2: Named result and individual column access
    result = bta.moving_average_convergence_divergence(df['close'])
    df['custom_MACD_12_26_9'] = result['MACD_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.moving_average_convergence_divergence(df['close']).add_prefix('moving_average_convergence_divergence_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.moving_average_convergence_divergence()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'MACD_12_26_9']].dropna()

    # Method 5: Equivalent public alias
    result = bta.macd(df['close'])

    # Method 6: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("moving_average_convergence_divergence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/m/macd.asp
"""


def test():
    """
    Test function for the moving_average_convergence_divergence indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the moving_average_convergence_divergence indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["moving_average_convergence_divergence"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
