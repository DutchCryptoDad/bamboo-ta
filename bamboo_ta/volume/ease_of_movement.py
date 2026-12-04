# -*- coding: utf-8 -*-
# ease_of_movement.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def ease_of_movement(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    eom_length: int = 14,
    seom_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Ease of Movement (EoM, EMV)."""
    min_period = max(eom_length, seom_length) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if high is None or low is None or volume is None:
        return None

    original_index = high.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    emv = ((high.diff(1) + low.diff(1)) * (high - low)) / (2 * volume)
    emv *= 100000000
    eom = emv / 100000

    min_periods = 0 if (isinstance(fillna, bool) and fillna) else seom_length
    seom = eom.rolling(seom_length, min_periods=min_periods).mean()

    columns = {
        "eom": eom,
        "seom": seom,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    result.index = original_index

    return result


ease_of_movement.__doc__ = """
Name:
    Ease of Movement (EoM, EMV)

Description:
    Ease of Movement (EoM, EMV) and Signal Ease of Movement (SMA of EoM)
        Relates an asset's price change to its volume and is useful for assessing trend strength.
        The SMA of the EoM serves as a signal line for the indicator. Positive values indicate
        the price is increasing with relative ease, while negative values suggest price is
        decreasing with relative ease.

        https://www.investopedia.com/terms/e/easeofmovement.asp

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - volume (pandas.Series): Traded volume.
    - eom_length (int): Controls the eom length calculation. Default is 14.
    - seom_length (int): Controls the seom length calculation. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``eom``, ``seom``.

Column meaning + practical usage:
    eom:
        Output component; interpret its level or state using the Description and Formula above.
    seom:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.ease_of_movement(df['high'], df['low'], df['volume'])

    # Method 2: Access an individual output
    result = bta.ease_of_movement(df['high'], df['low'], df['volume'])
    primary = result['eom']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/e/easeofmovement.asp
"""

def test():
    """
    Test function for the ease_of_movement indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ease_of_movement indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['ease_of_movement'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
