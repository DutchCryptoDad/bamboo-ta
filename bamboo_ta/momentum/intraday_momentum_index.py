"""Bamboo TA calculations for intraday momentum index."""

# -*- coding: utf-8 -*-
# intraday_momentum_index.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def intraday_momentum_index(
    open_: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Intraday Momentum Index (IMI)."""
    # Validate inputs
    open_ = verify_series(open_, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if open_ is None or close is None:
        return None

    # Calculate gains and losses using vectorized operations
    gain = np.where(close > open_, close - open_, 0)
    loss = np.where(close < open_, open_ - close, 0)

    # Convert to Series and calculate rolling sums
    gain_series = pd.Series(gain, index=close.index)
    loss_series = pd.Series(loss, index=close.index)

    up_sum = gain_series.rolling(window=length).sum()
    down_sum = loss_series.rolling(window=length).sum()

    # Calculate IMI (avoiding division by zero)
    total_sum = up_sum + down_sum
    result = 100 * up_sum / total_sum

    # Name result with parameter
    name = f"IMI_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


intraday_momentum_index.__doc__ = """
Name:
    Intraday Momentum Index (IMI)

Description:
    The Intraday Momentum Index combines candlestick analysis with relative strength
        index (RSI) principles to measure intraday momentum based on the relationship
        between the open and close prices.

Formula:
    Gain = max(0, Close - Open)  when Close > Open
        Loss = max(0, Open - Close)  when Close < Open
        IMI = 100 * Sum(Gain, length) / (Sum(Gain, length) + Sum(Loss, length))
        Interpretation:
        - Values range from 0 to 100 (similar to RSI)
        - Values > 70: Overbought conditions (strong intraday buying)
        - Values < 30: Oversold conditions (strong intraday selling)
        - Values near 50: Balanced intraday momentum
        - Crossovers of 50 line: Momentum shifts
        Unlike RSI which uses close-to-close changes, IMI uses open-to-close changes,
        making it more sensitive to intraday price action and gap behavior.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.intraday_momentum_index. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in IMI_14 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``IMI_14``.

Column meaning + practical usage:
    IMI_14:
        Track changes in IMI_14 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['IMI_14'] = bta.intraday_momentum_index(df['open'], df['close'])

    # Method 2: Named result and custom column
    result = bta.intraday_momentum_index(df['open'], df['close'])
    df['custom_intraday_momentum_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.intraday_momentum_index(df['open'], df['close']).rename('intraday_momentum_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.intraday_momentum_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'IMI_14']].dropna()

    # Method 5: Equivalent public alias
    result = bta.calculate_intraday_momentum_index(df['open'], df['close'])

    # Method 6: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("intraday_momentum_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/i/intraday-momentum-index.asp
"""


def test():
    """
    Test function for the intraday_momentum_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the intraday_momentum_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["intraday_momentum_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
