"""Bamboo TA calculations for fisher transform."""

# -*- coding: utf-8 -*-
# fisher_transform.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def fisher_transform(
    high: pd.Series,
    low: pd.Series,
    length: int = 9,
    signal: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Fisher Transform."""
    # Validate inputs
    high = verify_series(high, length)
    low = verify_series(low, length)
    offset = get_offset(offset)

    if high is None or low is None:
        return

    # Calculate HL2 (mid prices)
    hl2 = (high + low) / 2

    # Calculate highest and lowest values over the specified period
    highest_hl2 = hl2.rolling(window=length).max()
    lowest_hl2 = hl2.rolling(window=length).min()

    # Calculate the range and ensure it's not too small
    hl_range = highest_hl2 - lowest_hl2
    hl_range = hl_range.replace(0, 0.001)
    hl_range = pd.Series(np.where(hl_range < 0.001, 0.001, hl_range), index=hl_range.index)

    # Calculate the normalized price position in the range
    position = ((hl2 - lowest_hl2) / hl_range) - 0.5

    # Apply the Fisher Transform iteratively
    fisher_result = pd.Series(index=high.index, dtype="float64")
    v_prev = 0
    fisher_prev = 0

    # First values will be NaN until we have enough data
    fisher_result.iloc[: length - 1] = np.nan
    fisher_result.iloc[length - 1] = 0

    # Calculate Fisher Transform iteratively
    position_values = position.to_numpy()
    fisher_result_values = fisher_result.to_numpy(copy=True)
    for i in range(length, len(high)):
        v = 0.66 * position_values[i] + 0.67 * v_prev
        v = min(max(v, -0.999), 0.999)  # Bound v between -0.999 and 0.999
        fisher_result_values[i] = 0.5 * (np.log((1 + v) / (1 - v)) + fisher_prev)

        # Update previous values for next iteration
        v_prev = v
        fisher_prev = fisher_result_values[i]
    fisher_result.iloc[:] = fisher_result_values

    # Calculate the signal line
    signal_line = fisher_result.shift(signal)

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame(
        {f"FISHER_{length}": fisher_result, f"FISHER_SIGNAL_{length}": signal_line}
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


fisher_transform.__doc__ = """
Name:
    Fisher Transform

Description:
    The Fisher Transform is a technical indicator created by John F. Ehlers that
            converts prices into a Gaussian normal distribution. The indicator aims to
            identify significant price reversals by normalizing prices over a specified
            period and applying a mathematical formula to amplify and clarify price turning points.

Formula:
    HL2 = (High + Low) / 2
            Position = (HL2 - Lowest(HL2, length)) / (Highest(HL2, length) - Lowest(HL2, length)) - 0.5
            Value[i] = 0.66 * Position[i] + 0.67 * Value[i-1]
            Value = Constrained between -0.999 and +0.999
            Fisher[i] = 0.5 * ln((1 + Value) / (1 - Value)) + 0.5 * Fisher[i-1]
            The indicator consists of two lines: the Fisher Transform line and its signal line.
            A reversal signal is suggested when these two lines cross.
            Interpretation:
            - Positive values: Price is in upper half of range
            - Negative values: Price is in lower half of range
            - Crossovers: Fisher line crossing signal line indicates potential reversals
            - Extreme values (±3): Overbought/oversold conditions
            - Best used with trend confirmation

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.fisher_transform. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 8
    (FISHER_9); 9 (FISHER_SIGNAL_9).

Interpretation:
    Read FISHER_9 alongside FISHER_SIGNAL_9 on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 9.
    - signal (int): Signal smoothing window in bars. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``FISHER_9``, ``FISHER_SIGNAL_9``.

Column meaning + practical usage:
    FISHER_9:
        FISHER (Fisher Transform). Access this field with result['FISHER_9'].
    FISHER_SIGNAL_9:
        FISHER SIGNAL (Fisher Transform). Access this field with result['FISHER_SIGNAL_9'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['FISHER_9', 'FISHER_SIGNAL_9']
    df[columns] = bta.fisher_transform(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.fisher_transform(df['high'], df['low'])
    df['custom_FISHER_9'] = result['FISHER_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.fisher_transform(df['high'], df['low']).add_prefix('fisher_transform_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.fisher_transform()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'FISHER_9']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fisher_transform", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/f/fisher-transform.asp
"""


def test():
    """
    Test function for the fisher_transform indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the fisher_transform indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["fisher_transform"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
