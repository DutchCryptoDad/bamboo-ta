"""Bamboo TA calculations for percentage price oscillator."""

# -*- coding: utf-8 -*-
# percentage_price_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def percentage_price_oscillator(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Percentage Price Oscillator (PPO)."""
    # Validate inputs (use slow as minimum period)
    min_period = max(fast, slow, signal)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate fast and slow EMAs using shared utility
    ema_fast = calculate_ema(close, span=fast)
    ema_slow = calculate_ema(close, span=slow)

    # Calculate PPO (percentage difference)
    ppo_line = ((ema_fast - ema_slow) / ema_slow) * 100

    # Calculate signal line (EMA of PPO)
    signal_line = calculate_ema(ppo_line, span=signal)

    # Calculate histogram
    histogram = ppo_line - signal_line

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame(
        {
            f"PPO_{fast}_{slow}_{signal}": ppo_line,
            f"PPOs_{fast}_{slow}_{signal}": signal_line,
            f"PPOh_{fast}_{slow}_{signal}": histogram,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


percentage_price_oscillator.__doc__ = """
Name:
    Percentage Price Oscillator (PPO)

Description:
    The Percentage Price Oscillator (PPO) is a momentum oscillator that measures
            the difference between two EMAs as a percentage of the slow EMA. It's similar
            to MACD but expressed in percentage terms, making it easier to compare across
            different securities or time periods.

Formula:
    PPO = ((Fast EMA - Slow EMA) / Slow EMA) * 100
            Signal = EMA(PPO, signal_period)
            Histogram = PPO - Signal
            The PPO helps identify:
            - Trend direction: Positive values indicate uptrend, negative indicate downtrend
            - Momentum strength: Larger absolute percentages indicate stronger momentum
            - Signal crossovers: PPO crossing above/below signal line generates trading signals

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.percentage_price_oscillator. See
    Description and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (PPO_12_26_9, PPOs_12_26_9, PPOh_12_26_9).

Interpretation:
    Read PPO_12_26_9 alongside PPOs_12_26_9 on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``PPO_12_26_9``, ``PPOs_12_26_9``, ``PPOh_12_26_9``.

Column meaning + practical usage:
    PPO_12_26_9:
        PPO (Percentage Price Oscillator (PPO)). Access this field with result['PPO_12_26_9'].
    PPOs_12_26_9:
        PPOs (Percentage Price Oscillator (PPO)). Access this field with result['PPOs_12_26_9'].
    PPOh_12_26_9:
        PPOh (Percentage Price Oscillator (PPO)). Access this field with result['PPOh_12_26_9'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['PPO_12_26_9', 'PPOs_12_26_9', 'PPOh_12_26_9']
    df[columns] = bta.percentage_price_oscillator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.percentage_price_oscillator(df['close'])
    df['custom_PPO_12_26_9'] = result['PPO_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentage_price_oscillator(df['close']).add_prefix('percentage_price_oscillator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.percentage_price_oscillator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'PPO_12_26_9']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percentage_price_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/p/ppo.asp
"""


def test():
    """
    Test function for the percentage_price_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the percentage_price_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["percentage_price_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
