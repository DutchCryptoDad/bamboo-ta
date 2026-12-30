"""Bamboo TA calculations for tos standard deviation all."""

# -*- coding: utf-8 -*-
# tos_standard_deviation_all.py

import pandas as pd
import numpy as np


def _settings(df, column, stds, ddof):
    # Ensure the DataFrame contains the required column
    if column not in df.columns:
        raise KeyError(f"DataFrame must contain '{column}' column")

    # Validate parameters
    if stds is None:
        stds = [1, 2, 3]
    elif not isinstance(stds, list) or len(stds) == 0:
        raise ValueError("stds must be a non-empty list")

    # Ensure stds are positive and in ascending order
    if min(stds) <= 0:
        raise ValueError("All standard deviations must be positive")

    # Sort stds in ascending order
    stds = sorted(stds)

    # Validate ddof
    if not isinstance(ddof, int) or ddof < 0:
        raise ValueError("ddof must be a non-negative integer")

    return stds


def _causal(df, length, stds, ddof, column):
    """Fit only through each observation and retain the endpoint of that fit."""
    levels = _settings(df, column, stds, ddof)
    if length is not None and (not isinstance(length, int) or length <= 2):
        length = 30
    label = "TOS_STDEVALL" if length is None else f"TOS_STDEVALL_{length}"
    prices = df[column].to_numpy(dtype=float)
    columns = [f"{label}_LR"]
    for level in levels:
        columns.extend([f"{label}_L_{level}", f"{label}_U_{level}"])
    result = np.full((len(prices), len(columns)), np.nan)
    for end in range(2, len(prices) + 1):
        window = prices[0 if length is None else max(0, end - length) : end]
        x = np.arange(len(window))
        slope, intercept = np.polyfit(x, window, 1)
        point = result[end - 1, 0] = slope * x[-1] + intercept
        if len(window) > ddof:
            deviation = np.std(window, ddof=ddof)
            for i, level in enumerate(levels):
                result[end - 1, 2 * i + 1] = point - level * deviation
                result[end - 1, 2 * i + 2] = point + level * deviation
    return pd.DataFrame(result, index=df.index, columns=columns)


def tos_standard_deviation_all(
    df: pd.DataFrame, length: int = None, stds: list = None, ddof: int = 1, column: str = "close"
) -> pd.DataFrame:
    """TD Ameritrade's Think or Swim Standard Deviation All."""
    df_copy = df.copy()

    stds = _settings(df, column, stds, ddof)

    # Set up result DataFrame
    result = pd.DataFrame(index=df.index)

    # Determine the calculation length
    if length is None:
        # Use all available data
        calc_df = df_copy
        prop_name = "TOS_STDEVALL"
    else:
        # Validate length
        if not isinstance(length, int) or length <= 2:
            length = 30

        # Use only the specified length of data
        calc_df = df_copy.iloc[-length:]
        prop_name = f"TOS_STDEVALL_{length}"

    # Extract price series
    price = calc_df[column]

    # Create X indices for linear regression
    if isinstance(calc_df.index, pd.DatetimeIndex):
        X = np.arange(len(price))
    else:
        X = np.arange(len(price))

    # Calculate linear regression
    m, b = np.polyfit(X, price.values, 1)
    lr = pd.Series(m * X + b, index=price.index)

    # Calculate standard deviation
    stdev_val = np.std(price.values, ddof=ddof)

    # Set up result DataFrame with the linear regression line
    start = len(result) - len(lr)
    result.loc[:, f"{prop_name}_LR"] = np.nan
    result.iloc[start:, result.columns.get_loc(f"{prop_name}_LR")] = (lr).to_numpy()

    # Create upper and lower bands for each standard deviation level
    for i in stds:
        lower_col = f"{prop_name}_L_{i}"
        upper_col = f"{prop_name}_U_{i}"

        result.loc[:, lower_col] = np.nan
        result.loc[:, upper_col] = np.nan

        result.iloc[start:, result.columns.get_loc(lower_col)] = (lr - i * stdev_val).to_numpy()
        result.iloc[start:, result.columns.get_loc(upper_col)] = (lr + i * stdev_val).to_numpy()

    # Create a list of column names to return
    cols = [f"{prop_name}_LR"]
    for i in stds:
        cols.append(f"{prop_name}_L_{i}")
        cols.append(f"{prop_name}_U_{i}")

    return result[cols]


tos_standard_deviation_all.__doc__ = """
Name:
    TD Ameritrade's Think or Swim Standard Deviation All

Description:
    A port of TD Ameritrade's Think or Swim Standard Deviation All indicator which
        returns the standard deviation of data for the entire plot or for the interval
        of the last bars defined by the length parameter.
        This indicator creates a linear regression line along with upper and lower bands
        at specified standard deviation levels. It can be used to identify potential
        price targets and areas of support and resistance.

        https://tlc.thinkorswim.com/center/reference/thinkScript/Functions/Statistical/StDevAll

    One fit and one price standard deviation describe the selected sample.
    Earlier points can change as new bars arrive. For a decision at bar t,
    pass only rows through t and read the last row. Repeat at each cutoff.
    A fixed length selects the trailing sample, not a series of rolling fits.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.tos_standard_deviation_all. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    stds = _settings(df, column, stds, ddof)
    X = np.arange(len(price))
    X = np.arange(len(price))
    m, b = np.polyfit(X, price.values, 1)
    lr = pd.Series(m * X + b, index=price.index)
    stdev_val = np.std(price.values, ddof=ddof)
    result.iloc[start:, result.columns.get_loc(f'{prop_name}_LR')] = lr.to_numpy()
    result.iloc[start:, result.columns.get_loc(lower_col)] = (lr - i * stdev_val).to_numpy()

Availability:
    Full-sample fits revise history. Use lookahead=False for point-in-time results. Default
    reference input, before filling or shifting: Leading missing rows by column: 0
    (TOS_STDEVALL_LR, TOS_STDEVALL_L_1, TOS_STDEVALL_U_1, TOS_STDEVALL_L_2, TOS_STDEVALL_U_2,
    TOS_STDEVALL_L_3, TOS_STDEVALL_U_3).

Interpretation:
    Read TOS_STDEVALL_LR alongside TOS_STDEVALL_L_1 on the same row. The individual fields are
    described below.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - length (int): Primary lookback length. Default is None.
    - stds (list): Used in _settings(df, column, stds, ddof). Default is None.
    - ddof (int): Degrees of freedom subtracted from the sample size in the divisor. Default is 1.
    - column (str): Name of the input column. Default is 'close'.

Returns:
    pd.DataFrame: Columns ``TOS_STDEVALL_LR``, ``TOS_STDEVALL_L_1``, ``TOS_STDEVALL_U_1``, ``TOS_STDEVALL_L_2``, ``TOS_STDEVALL_U_2``, ``TOS_STDEVALL_L_3``, ``TOS_STDEVALL_U_3``.

Column meaning + practical usage:
    TOS_STDEVALL_LR:
        TOS STDEVALL LR (TD Ameritrade's Think or Swim Standard Deviation All). Access this
        field with result['TOS_STDEVALL_LR'].
    TOS_STDEVALL_L_1:
        TOS STDEVALL L (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_L_1'].
    TOS_STDEVALL_U_1:
        TOS STDEVALL U (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_U_1'].
    TOS_STDEVALL_L_2:
        TOS STDEVALL L (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_L_2'].
    TOS_STDEVALL_U_2:
        TOS STDEVALL U (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_U_2'].
    TOS_STDEVALL_L_3:
        TOS STDEVALL L (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_L_3'].
    TOS_STDEVALL_U_3:
        TOS STDEVALL U (TD Ameritrade's Think or Swim Standard Deviation All). Access this field
        with result['TOS_STDEVALL_U_3'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TOS_STDEVALL_LR', 'TOS_STDEVALL_L_1', 'TOS_STDEVALL_U_1', 'TOS_STDEVALL_L_2', 'TOS_STDEVALL_U_2', 'TOS_STDEVALL_L_3', 'TOS_STDEVALL_U_3']
    df[columns] = bta.tos_standard_deviation_all(df)

    # Method 2: Named result and individual column access
    result = bta.tos_standard_deviation_all(df)
    df['custom_TOS_STDEVALL_LR'] = result['TOS_STDEVALL_LR']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.tos_standard_deviation_all(df).add_prefix('tos_standard_deviation_all_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TOS_STDEVALL_LR']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.tos_standard_deviation_all()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("tos_standard_deviation_all", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://tlc.thinkorswim.com/center/reference/thinkScript/Functions/Statistical/StDevAll
"""


def test():
    """
    Test function for the tos_standard_deviation_all indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the tos_standard_deviation_all indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["tos_standard_deviation_all"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
