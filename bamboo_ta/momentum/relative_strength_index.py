"""Bamboo TA calculations for relative strength index."""

# -*- coding: utf-8 -*-
# relative_strength_index.py (refactored)
from numbers import Integral

import pandas as pd
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import verify_series, get_offset


def relative_strength_index(
    close: pd.Series,
    period: int = 14,
    scalar: float = 100,
    offset: int = 0,
    fillna: float = None,
    *,
    drift: int = 1,
    tradingview: bool = False,
) -> pd.Series:
    """Relative Strength Index (RSI)."""
    if isinstance(drift, bool) or not isinstance(drift, Integral) or drift < 1:
        raise ValueError("drift must be a positive integer")

    close = verify_series(close, period)
    offset = get_offset(offset)

    if close is None:
        return

    # Calculate price changes
    delta = close.diff(int(drift))

    # Separate gains and losses (CoW-safe via clip)
    positive = delta.clip(lower=0)
    negative = delta.clip(upper=0).abs()

    if tradingview:
        positive_avg = seeded_rma(positive, period)
        negative_avg = seeded_rma(negative, period)
    else:
        # Normalized weights from the first valid difference, without an SMA seed.
        alpha = 1.0 / period
        positive_avg = positive.ewm(
            alpha=alpha, adjust=True, ignore_na=False, min_periods=period
        ).mean()
        negative_avg = negative.ewm(
            alpha=alpha, adjust=True, ignore_na=False, min_periods=period
        ).mean()

    # Calculate RSI
    result = scalar * positive_avg / (positive_avg + negative_avg)

    # Apply offset
    if offset != 0:
        result = result.shift(offset)

    # Fill NaN values
    if fillna is not None:
        result = result.fillna(fillna)

    # Name result with parameters
    result.name = f"RSI_{period}" if drift == 1 else f"RSI_{period}_D{drift}"
    return result


relative_strength_index.__doc__ = """
Name:
    Relative Strength Index (RSI)

Description:
    RSI measures the magnitude of recent price changes to evaluate overbought or oversold
            conditions in the price of a stock or other asset. This implementation follows
            the pandas-ta library approach, which uses EWM (Exponential Weighted Moving Average)
            with alpha=1/period and adjusted weights.
            The RSI oscillates between 0 and 100. Traditionally, readings above 70 indicate
            overbought conditions, while readings below 30 indicate oversold conditions.

Formula:
    1. Calculate price changes: delta = close - close[t - drift]
            2. Separate gains (positive deltas) and losses (negative deltas)
            3. Average gains and losses using adjusted EWM(alpha=1/period)
            4. RSI = 100 * avg_gain / (avg_gain + avg_loss)

    By default, uses adjusted exponential weights, with no future observations. This
    differs from the simple-average seed and recursive update of classic
    Wilder RSI. A gap also invalidates the difference drift bars later.
    Missing differences do not count toward the minimum period. After
    warm-up they retain the previous estimate while weights age.
    With the default scalar, gains only give 100, losses only give 0,
    and a completely flat series stays undefined unless filled.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.relative_strength_index. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 14 leading missing rows.

Interpretation:
    With the default scale, 50 means equal average gains and losses. Values above 50 indicate
    larger average gains. A flat window can make the ratio undefined.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 14.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (float): Optional missing-value fill directive. Default is None.
    - tradingview (bool): Seed gains and losses with their first period valid differences, then use Wilder smoothing without aging gaps. Default is False.
    - drift (int): Positive bar distance between closes. Default is 1.

Returns:
    pd.Series: Values named ``RSI_14`` by default, or e.g. ``RSI_14_D5`` for drift 5.

Column meaning + practical usage:
    RSI_14:
        With the default scale, 50 means equal average gains and losses. Values above 50
        indicate larger average gains. A flat window can make the ratio undefined.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['RSI_14'] = bta.relative_strength_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_strength_index(df['close'])
    df['custom_relative_strength_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_strength_index(df['close']).rename('relative_strength_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'RSI_14']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.relative_strength_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_strength_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/r/rsi.asp
            https://github.com/twopirllc/pandas-ta/blob/main/pandas_ta/momentum/rsi.py
"""


def test():
    """
    Test function for the relative_strength_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the relative_strength_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["relative_strength_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
