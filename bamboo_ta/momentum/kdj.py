"""Bamboo TA calculations for kdj."""

# -*- coding: utf-8 -*-
# kdj.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def kdj(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 9,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """KDJ Indicator."""
    # Validate inputs
    min_period = length + signal
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return

    # Calculate highest high and lowest low over the specified period
    highest_high = high.rolling(window=length).max()
    lowest_low = low.rolling(window=length).min()

    # Calculate Fast K (same as in Stochastic)
    hl_range = highest_high - lowest_low
    hl_range = hl_range.replace(0, np.nan)  # Avoid division by zero
    fastk = 100 * (close - lowest_low) / hl_range

    # Calculate K using RMA (Wilder's Smoothing Method)
    alpha_k = 1 / signal
    k = fastk.ewm(alpha=alpha_k, adjust=False).mean()

    # Calculate D using RMA on K
    d = k.ewm(alpha=alpha_k, adjust=False).mean()

    # Calculate J line
    j = 3 * k - 2 * d

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame(
        {f"K_{length}_{signal}": k, f"D_{length}_{signal}": d, f"J_{length}_{signal}": j}
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


kdj.__doc__ = """
Name:
    KDJ Indicator

Description:
    The KDJ indicator, also known as the Random Index, is a technical indicator used
            to analyze market momentum and trend reversals. It is a modification of the
            Stochastic Oscillator with an additional J line that represents the divergence
            of the D value from the K.

Formula:
    Fast K = 100 * (Close - Lowest(Low, length)) / (Highest(High, length) - Lowest(Low, length))
            K = RMA(Fast K, signal)  [Wilder's smoothing]
            D = RMA(K, signal)
            J = 3 * K - 2 * D
            The indicator consists of three lines:
            - K line: Smoothed stochastic value (similar to %K)
            - D line: Smoothed K line (similar to %D)
            - J line: Divergence indicator (3K - 2D) - can exceed 0-100 range
            Interpretation:
            - K > D: Bullish momentum
            - K < D: Bearish momentum
            - J > 100: Extreme overbought
            - J < 0: Extreme oversold
            - J line crossovers provide early signals
            - Popular in Asian markets

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.kdj. See Description and More info for
    background and references.

Availability:
    Leading missing rows on the default reference input: 8
    (K_9_3, D_9_3, J_9_3).

Interpretation:
    Read K_9_3 alongside D_9_3 on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 9.
    - signal (int): Signal smoothing window in bars. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``K_9_3``, ``D_9_3``, ``J_9_3``.

Column meaning + practical usage:
    K_9_3:
        K (KDJ Indicator). Access this field with result['K_9_3'].
    D_9_3:
        D (KDJ Indicator). Access this field with result['D_9_3'].
    J_9_3:
        J (KDJ Indicator). Access this field with result['J_9_3'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['K_9_3', 'D_9_3', 'J_9_3']
    df[columns] = bta.kdj(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.kdj(df['high'], df['low'], df['close'])
    df['custom_K_9_3'] = result['K_9_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.kdj(df['high'], df['low'], df['close']).add_prefix('kdj_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'K_9_3']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.kdj()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kdj", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/s/stochasticoscillator.asp
"""


def test():
    """
    Test function for the kdj indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the kdj indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["kdj"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
