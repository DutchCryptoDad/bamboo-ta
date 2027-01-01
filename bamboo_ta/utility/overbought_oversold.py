"""Bamboo TA calculations for overbought oversold."""

# -*- coding: utf-8 -*-
# overbought_oversold.py
import numpy as np
import pandas as pd


def overbought_oversold(
    df: pd.DataFrame,
    indicator_col: str,
    overbought_value: float = 75,
    oversold_value: float = 30,
    previous_rows: int = 5,
) -> pd.Series:
    """Overbought/Oversold (OBOS) Indicator."""
    if indicator_col not in df.columns:
        raise ValueError(f"Column '{indicator_col}' not found in the DataFrame.")

    # Create arrays for efficiency
    indicator = df[indicator_col].values
    obos_condition = np.full(len(df), "neutral", dtype=object)

    # Determine 'overbought' and 'oversold'
    obos_condition[indicator > overbought_value] = "overbought"
    obos_condition[indicator < oversold_value] = "oversold"

    # Determine 'overbought_trigger' and 'oversold_trigger' conditions
    for i in range(previous_rows, len(df)):
        if obos_condition[i] == "neutral":
            previous_values = indicator[i - previous_rows : i]
            if (previous_values < oversold_value).any():
                obos_condition[i] = "oversold_trigger"
            elif (previous_values > overbought_value).any():
                obos_condition[i] = "overbought_trigger"

    return pd.Series(obos_condition, index=df.index, name="obos_condition")


overbought_oversold.__doc__ = """
Name:
    Overbought/Oversold (OBOS) Indicator

Description:
    This function analyzes an oscillator-type indicator (like RSI, Stochastic, etc.)
        and categorizes market conditions as overbought, oversold, or in trigger states.
        It not only identifies when the indicator is currently in extreme territory but
        also detects when the indicator has recently been in extreme territory but has
        now returned to neutral levels - these are the "trigger" conditions that often
        represent good entry points.

        Oscillator indicators typically fluctuate between fixed boundaries (often 0-100)
        and help identify market extremes. Values above a certain threshold (e.g., 70-80)
        suggest overbought conditions, while values below another threshold (e.g., 20-30)
        suggest oversold conditions.
        The "trigger" conditions identified by this function are particularly valuable
        as they often represent potential reversal points with better risk/reward ratios
        than entering during extreme readings.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.overbought_oversold. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    previous_values = indicator[i - previous_rows:i]

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in obos_condition between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - indicator_col (str): Used in indicator_col not in df.columns.
    - overbought_value (float): Used in indicator > overbought_value. Default is 75.
    - oversold_value (float): Used in indicator < oversold_value. Default is 30.
    - previous_rows (int): Used in i - previous_rows. Default is 5.

Returns:
    pd.Series: Values named ``obos_condition``.

Column meaning + practical usage:
    obos_condition:
        Track changes in obos_condition between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['obos_condition'] = bta.overbought_oversold(df, 'close')

    # Method 2: Named result and custom column
    result = bta.overbought_oversold(df, 'close')
    df['custom_overbought_oversold'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.overbought_oversold(df, 'close').rename('overbought_oversold_joined')
    df = df.join(joined)

    # Practical usage: inspect the distribution of overbought/oversold states
    state_counts = df['obos_condition'].value_counts(dropna=False)

    # Method 4: Call through the pandas accessor
    result = df.bta.overbought_oversold(df=df, indicator_col='close')

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("overbought_oversold", alias="feature", df=df, indicator_col='close')
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the overbought_oversold indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the overbought_oversold indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["overbought_oversold"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
