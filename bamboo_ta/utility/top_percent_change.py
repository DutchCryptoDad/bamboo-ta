"""Bamboo TA calculations for top percent change."""

# -*- coding: utf-8 -*-
# top_percent_change.py
import pandas as pd


def top_percent_change(df: pd.DataFrame, length: int = 0) -> pd.Series:
    """Top Percent Change."""
    # Ensure the required columns are in the DataFrame
    if not {"open", "close"}.issubset(df.columns):
        raise ValueError("DataFrame must contain 'open' and 'close' columns.")

    if length == 0:
        # Calculate percentage change for the current open and close prices
        percent_change = (df["open"] - df["close"]) / df["close"]
    else:
        # Calculate percentage change from the range maximum open price
        max_open = df["open"].rolling(window=length).max()
        percent_change = (max_open - df["close"]) / df["close"]

    return percent_change


top_percent_change.__doc__ = """
Name:
    Top Percent Change

Description:
    This indicator calculates the percentage change between a price and a reference price.
        When length=0, it measures the percent difference between the open and close of the current bar.
        When length>0, it measures the percent difference between the maximum open price over the
        lookback period and the current close price.
        The indicator is useful for identifying potential reversal points after significant price movements
        and can be used in momentum and mean-reversion strategies.

        https://www.investopedia.com/terms/p/percentage-change.asp

Sources:
    Bamboo TA implementation in bamboo_ta.utility.top_percent_change. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    percent_change = (df['open'] - df['close']) / df['close']
    max_open = df['open'].rolling(window=length).max()
    percent_change = (max_open - df['close']) / df['close']

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    pd.Series: Values named ``top_percent_change``.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is 0.

Returns:
    pd.Series: Values named ``top_percent_change``.

Column meaning + practical usage:
    top_percent_change:
        pd.Series: Values named ``top_percent_change``.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['top_percent_change'] = bta.top_percent_change(df)

    # Method 2: Named result and custom column
    result = bta.top_percent_change(df)
    df['custom_top_percent_change'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.top_percent_change(df).rename('top_percent_change_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'top_percent_change']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.top_percent_change(df=df)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("top_percent_change", alias="feature", df=df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/p/percentage-change.asp
"""


def test():
    """
    Test function for the top_percent_change indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the top_percent_change indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["top_percent_change"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
