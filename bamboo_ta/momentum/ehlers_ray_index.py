"""Bamboo TA calculations for ehlers ray index."""

# -*- coding: utf-8 -*-
# ehlers_ray_index.py (refactored)
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, calculate_ema, finalize_dataframe


def ehlers_ray_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Ehlers Ray Index (Elder Ray Index)."""
    # Validate inputs
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return

    # Calculate EMA using shared utility
    ema = calculate_ema(close, span=length)

    # Calculate Bull Power and Bear Power
    bull_power = high - ema
    bear_power = low - ema

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame({f"BULL_POWER_{length}": bull_power, f"BEAR_POWER_{length}": bear_power})

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ehlers_ray_index.__doc__ = """
Name:
    Ehlers Ray Index (Elder Ray Index)

Description:
    The Ehlers Ray Index, also known as Elder Ray Index, was developed by Dr. Alexander
        Elder. It consists of two separate indicators: Bull Power and Bear Power, which
        are designed to measure the strength of buyers and sellers in the market.

Formula:
    EMA = EMA(Close, length)
        Bull Power = High - EMA
        Bear Power = Low - EMA
        Interpretation:
        - Bull Power > 0: Buyers pushing price above the consensus (bullish)
        - Bull Power < 0: Buyers unable to push price above consensus (weak)
        - Bear Power < 0: Sellers pushing price below the consensus (bearish)
        - Bear Power > 0: Sellers unable to push price below consensus (weak)
        Best used with trend analysis:
        - In uptrend: Look for Bear Power negative but rising (buying opportunity)
        - In downtrend: Look for Bull Power positive but falling (selling opportunity)

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.ehlers_ray_index. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (BULL_POWER_13, BEAR_POWER_13).

Interpretation:
    Read BULL_POWER_13 alongside BEAR_POWER_13 on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``BULL_POWER_13``, ``BEAR_POWER_13``.

Column meaning + practical usage:
    BULL_POWER_13:
        BULL POWER (Ehlers Ray Index (Elder Ray Index)). Access this field with
        result['BULL_POWER_13'].
    BEAR_POWER_13:
        BEAR POWER (Ehlers Ray Index (Elder Ray Index)). Access this field with
        result['BEAR_POWER_13'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['BULL_POWER_13', 'BEAR_POWER_13']
    df[columns] = bta.ehlers_ray_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ehlers_ray_index(df['high'], df['low'], df['close'])
    df['custom_BULL_POWER_13'] = result['BULL_POWER_13']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ehlers_ray_index(df['high'], df['low'], df['close']).add_prefix('ehlers_ray_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'BULL_POWER_13']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.ehlers_ray_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ehlers_ray_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/e/elderray.asp
"""


def test():
    """
    Test function for the ehlers_ray_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ehlers_ray_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ehlers_ray_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
