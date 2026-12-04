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
    result = pd.DataFrame({
        f'MACD_{fast}_{slow}_{signal}': macd_line,
        f'MACDs_{fast}_{slow}_{signal}': signal_line,
        f'MACDh_{fast}_{slow}_{signal}': histogram
    })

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

Parameters:
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 12.
    - slow (int): Controls the slow calculation. Default is 26.
    - signal (int): Controls the signal calculation. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``MACD_12_26_9``, ``MACDs_12_26_9``, ``MACDh_12_26_9``.

Column meaning + practical usage:
    MACD_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    MACDs_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.
    MACDh_12_26_9:
        Output component; interpret its level or state using the Description and Formula above.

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
        test_indicator(globals()['moving_average_convergence_divergence'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
