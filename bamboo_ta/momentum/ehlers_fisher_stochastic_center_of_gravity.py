"""Bamboo TA calculations for ehlers fisher stochastic center of gravity."""

# -*- coding: utf-8 -*-
# ehlers_fisher_stochastic_center_of_gravity.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def ehlers_fisher_stochastic_center_of_gravity(
    high: pd.Series,
    low: pd.Series,
    length: int = 8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Ehlers Fisher Stochastic Center of Gravity."""
    # Validate inputs
    min_period = length + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return

    # Calculate mid price
    price = (high + low) / 2

    # The first length + 1 bars contribute zeros to both smoothing stages.
    start = length + 1
    values = price.to_numpy()
    numerator = np.zeros(len(price) - start, dtype=values.dtype)
    denominator = np.zeros_like(numerator)
    for lag in range(length):
        sample = values[start - lag : len(price) - lag]
        numerator += (lag + 1) * sample
        denominator += sample

    cg = pd.Series(0.0, index=price.index)
    with np.errstate(divide="ignore", invalid="ignore"):
        cg.iloc[start:] = np.where(
            denominator != 0, (length + 1) / 2 - numerator / denominator, 0.0
        )
    window = cg.rolling(length, min_periods=1)
    minimum = window.min()
    spread = window.max() - minimum
    scaled = ((cg - minimum) / spread).where(spread != 0, 0.0)
    denom_series = (
        4 * scaled + 3 * scaled.shift(1) + 2 * scaled.shift(2) + scaled.shift(3, fill_value=0)
    ) / 10
    denom_series.iloc[:start] = 0.0

    # Calculate V3 (Fisher Transform) and Trigger
    v3 = 0.5 * np.log((1 + 1.98 * (denom_series - 0.5)) / (1 - 1.98 * (denom_series - 0.5)))
    trigger = v3.shift(1)

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame({f"CG_{length}": v3, f"TRIGGER_{length}": trigger})

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ehlers_fisher_stochastic_center_of_gravity.__doc__ = """
Name:
    Ehlers Fisher Stochastic Center of Gravity

Description:
    The Fisher Stochastic Center of Gravity indicator, developed by John Ehlers,
        is used to identify potential turning points in the market by calculating
        the center of gravity of price movements. It combines center of gravity
        oscillator with stochastic normalization and Fisher Transform to create
        a sensitive momentum indicator.
        The indicator calculates:
        1. Center of Gravity (CG) of price over the period
        2. Stochastic normalization of CG values
        3. Fisher Transform applied to the stochastic values
        Interpretation:
        - CG line crossing trigger line: Potential reversals
        - Extreme values: Overbought/oversold conditions
        - Best used with trend confirmation
        - Works well for identifying early turning points

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.ehlers_fisher_stochastic_center_of_gravity.
    See Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length + 1
    price = (high + low) / 2
    start = length + 1
    sample = values[start - lag:len(price) - lag]
    cg = pd.Series(0.0, index=price.index)
    cg.iloc[start:] = np.where(denominator != 0, (length + 1) / 2 - numerator / denominator, 0.0)
    minimum = window.min()
    spread = window.max() - minimum

Availability:
    Leading missing rows on the default reference input: 0
    (CG_8); 1 (TRIGGER_8).

Interpretation:
    Read CG_8 alongside TRIGGER_8 on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 8.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``CG_8``, ``TRIGGER_8``.

Column meaning + practical usage:
    CG_8:
        CG (Ehlers Fisher Stochastic Center of Gravity). Access this field with result['CG_8'].
    TRIGGER_8:
        TRIGGER (Ehlers Fisher Stochastic Center of Gravity). Access this field with
        result['TRIGGER_8'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['CG_8', 'TRIGGER_8']
    df[columns] = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low'])
    df['custom_CG_8'] = result['CG_8']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ehlers_fisher_stochastic_center_of_gravity(df['high'], df['low']).add_prefix('ehlers_fisher_stochastic_center_of_gravity_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ehlers_fisher_stochastic_center_of_gravity()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'CG_8']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ehlers_fisher_stochastic_center_of_gravity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://ninjatraderecosystem.com/user-app-share-download/john-ehlers-the-fisher-stochastic-center-of-gravity/
        https://www.tradingview.com/script/TLjl71aL-Ehlers-Fisher-Stochastic-Center-Of-Gravity-CC/
"""


def test():
    """
    Test function for the ehlers_fisher_stochastic_center_of_gravity indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ehlers_fisher_stochastic_center_of_gravity indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ehlers_fisher_stochastic_center_of_gravity"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
