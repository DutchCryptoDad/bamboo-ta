"""Bamboo TA calculations for chande momentum oscillator."""

# -*- coding: utf-8 -*-
# chande_momentum_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def chande_momentum_oscillator(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Chande Momentum Oscillator."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    # Calculate price momentum (change from previous close)
    mom = close.diff()

    # Separate positive and negative momentum
    pos_mom = mom.where(mom > 0, 0)  # Keep gains, zero out losses
    neg_mom = -mom.where(mom < 0, 0)  # Keep losses (as positive), zero out gains

    # Sum positive and negative momentum over rolling window
    sum_gains = pos_mom.rolling(window=length).sum()
    sum_losses = neg_mom.rolling(window=length).sum()

    # Calculate CMO: normalized difference between gains and losses
    result = 100 * (sum_gains - sum_losses) / (sum_gains + sum_losses)

    # Name result with parameters
    name = f"CMO_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


chande_momentum_oscillator.__doc__ = """
Name:
    Chande Momentum Oscillator

Description:
    The Chande Momentum Oscillator (CMO) is a technical momentum indicator developed
        by Tushar Chande. It measures the amount that an asset's price has changed over
        a specified period of time.

Formula:
    The CMO oscillates between +100 and -100. Readings above +50 indicate overbought
        conditions, while readings below -50 indicate oversold conditions. It can be used
        to identify potential trend reversals and momentum shifts.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.chande_momentum_oscillator. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in CMO_14 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CMO_14``.

Column meaning + practical usage:
    CMO_14:
        Track changes in CMO_14 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CMO_14'] = bta.chande_momentum_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.chande_momentum_oscillator(df['close'])
    df['custom_chande_momentum_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chande_momentum_oscillator(df['close']).rename('chande_momentum_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.chande_momentum_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CMO_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chande_momentum_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/c/chandemomentumoscillator.asp
"""


def test():
    """
    Test function for the chande_momentum_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the chande_momentum_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["chande_momentum_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
