"""Bamboo TA calculations for stochastics oscillator."""

# -*- coding: utf-8 -*-
# stochastics_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def stochastics_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    window: int = 14,
    smooth_window: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Stochastic Oscillator."""
    # Validate inputs
    high = verify_series(high, window)
    low = verify_series(low, window)
    close = verify_series(close, window)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return

    # Calculate rolling min/max
    lowest_low = low.rolling(window=window).min()
    highest_high = high.rolling(window=window).max()

    # Calculate %K (fast stochastic)
    stoch_k = 100 * (close - lowest_low) / (highest_high - lowest_low)

    # Calculate %D (slow stochastic / signal line)
    stoch_d = stoch_k.rolling(window=smooth_window).mean()

    # Calculate histogram
    stoch_hist = stoch_k - stoch_d

    columns = {
        f"STOCH_K_{window}_{smooth_window}": stoch_k,
        f"STOCH_D_{window}_{smooth_window}": stoch_d,
        f"STOCH_H_{window}_{smooth_window}": stoch_hist,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


stochastics_oscillator.__doc__ = """
Name:
    Stochastic Oscillator

Description:
    The Stochastic Oscillator is a momentum indicator comparing a particular
        closing price of a security to a range of its prices over a certain period.
        It consists of two lines:
        - %K line: The main stochastic line showing current price relative to range
        - %D line: The signal line (SMA of %K)

Formula:
    %K = 100 * (Close - Lowest Low) / (Highest High - Lowest Low)
        %D = SMA(%K, smooth_window)
        The oscillator ranges from 0 to 100:
        - Above 80: Overbought conditions
        - Below 20: Oversold conditions
        - Crossovers between %K and %D generate trading signals

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.stochastics_oscillator. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 13
    (STOCH_K_14_3); 15 (STOCH_D_14_3, STOCH_H_14_3).

Interpretation:
    Read STOCH_K_14_3 alongside STOCH_D_14_3 on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - window (int): Number of observations in the window. Default is 14.
    - smooth_window (int): Used in stoch_k.rolling(window=smooth_window). Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``STOCH_K_14_3``, ``STOCH_D_14_3``, ``STOCH_H_14_3``.

Column meaning + practical usage:
    STOCH_K_14_3:
        STOCH K (Stochastic Oscillator). Access this field with result['STOCH_K_14_3'].
    STOCH_D_14_3:
        STOCH D (Stochastic Oscillator). Access this field with result['STOCH_D_14_3'].
    STOCH_H_14_3:
        STOCH H (Stochastic Oscillator). Access this field with result['STOCH_H_14_3'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['STOCH_K_14_3', 'STOCH_D_14_3', 'STOCH_H_14_3']
    df[columns] = bta.stochastics_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastics_oscillator(df['high'], df['low'], df['close'])
    df['custom_STOCH_K_14_3'] = result['STOCH_K_14_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastics_oscillator(df['high'], df['low'], df['close']).add_prefix('stochastics_oscillator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'STOCH_K_14_3']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.stochastics_oscillator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastics_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/s/stochasticoscillator.asp
"""


def test():
    """
    Test function for the stochastics_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the stochastics_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["stochastics_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
