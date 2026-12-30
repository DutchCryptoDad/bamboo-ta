"""Bamboo TA calculations for bbw expansion."""

# -*- coding: utf-8 -*-
# bbw_expansion.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def bbw_expansion(
    close: pd.Series,
    length: int = 20,
    std_dev: float = 2.0,
    ddof: int = 0,
    mult: float = 1.05,
    rolling_window: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Bollinger Band Width (BBW) Expansion Detector."""
    min_period = max(length, rolling_window)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    middle = close.rolling(window=length).mean()
    stdev = close.rolling(window=length).std(ddof=ddof)
    upper = middle + std_dev * stdev
    lower = middle - std_dev * stdev

    middle_safe = middle.replace(0, np.nan)
    bb_width = (upper - lower) / middle_safe
    rolling_max = bb_width.rolling(window=rolling_window).max()
    expansion = (bb_width > (rolling_max * mult)).astype(int)

    columns = {
        "bb_width": bb_width,
        "bbw_expansion": expansion,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


bbw_expansion.__doc__ = """
Name:
    Bollinger Band Width (BBW) Expansion Detector

Description:
    Detects if the Bollinger Band Width (BBW) of the last observation exceeds a
        rolling maximum by a specified multiplier. This can signal a potential increase
        in market volatility. The Bollinger Band Width is calculated as
        (Upper Band - Lower Band) / Middle Band, and is a measure of volatility.
        This indicator requires the bta.bollinger_bands function to be used in the dataframe too.

        https://tradingview.com/support/solutions/43000501971-bollinger-bands-width/

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.bbw_expansion. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(length, rolling_window)
    middle = close.rolling(window=length).mean()
    stdev = close.rolling(window=length).std(ddof=ddof)
    upper = middle + std_dev * stdev
    lower = middle - std_dev * stdev
    middle_safe = middle.replace(0, np.nan)
    bb_width = (upper - lower) / middle_safe
    rolling_max = bb_width.rolling(window=rolling_window).max()

Availability:
    Leading missing rows on the default reference input: 19
    (bb_width); 0 (bbw_expansion).

Interpretation:
    Read bb_width alongside bbw_expansion on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - std_dev (float): Distance in standard deviations. Default is 2.0.
    - ddof (int): Degrees of freedom subtracted from the sample size in the divisor. Default is 0.
    - mult (float): Multiplier for the calculated distance. Default is 1.05.
    - rolling_window (int): Used in max(length, rolling_window). Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``bb_width``, ``bbw_expansion``.

Column meaning + practical usage:
    bb_width:
        Band separation. Compare successive values to track expansion and contraction.
    bbw_expansion:
        Calculation in local variables: (bb_width > rolling_max * mult).astype(int)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['bb_width', 'bbw_expansion']
    df[columns] = bta.bbw_expansion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.bbw_expansion(df['close'])
    df['custom_bb_width'] = result['bb_width']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.bbw_expansion(df['close']).add_prefix('bbw_expansion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.bbw_expansion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'bb_width']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bbw_expansion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://tradingview.com/support/solutions/43000501971-bollinger-bands-width/
"""


def test():
    """
    Test function for the bbw_expansion indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the bbw_expansion indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["bbw_expansion"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
