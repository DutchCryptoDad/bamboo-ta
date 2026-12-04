# -*- coding: utf-8 -*-
# smi_ergodic_indicator.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def smi_ergodic_indicator(
    close: pd.Series,
    fast: int = 5,
    slow: int = 20,
    signal: int = 5,
    scalar: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Smi Ergodic Indicator."""
    min_period = slow + signal
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    momentum = close.diff()
    abs_momentum = momentum.abs()

    smooth1 = momentum.ewm(span=slow, adjust=False).mean()
    smooth2 = smooth1.ewm(span=fast, adjust=False).mean()

    abs_smooth1 = abs_momentum.ewm(span=slow, adjust=False).mean()
    abs_smooth2 = abs_smooth1.ewm(span=fast, adjust=False).mean()

    tsi = scalar * (smooth2 / abs_smooth2)
    tsi_signal = tsi.ewm(span=signal, adjust=False).mean()
    tsi_osc = tsi - tsi_signal

    columns = {
        f"SMI_{fast}_{slow}_{signal}": tsi * 100,
        f"SMI_SIGNAL_{fast}_{slow}_{signal}": tsi_signal * 100,
        f"SMI_HIST_{fast}_{slow}_{signal}": tsi_osc * 100,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


smi_ergodic_indicator.__doc__ = """
Name:
    Smi Ergodic Indicator

Description:
    SMI Ergodic Indicator

Parameters:
    - close (pandas.Series): Closing prices.
    - fast (int): Controls the fast calculation. Default is 5.
    - slow (int): Controls the slow calculation. Default is 20.
    - signal (int): Controls the signal calculation. Default is 5.
    - scalar (float): Controls the scalar calculation. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMI_5_20_5``, ``SMI_SIGNAL_5_20_5``, ``SMI_HIST_5_20_5``.

Column meaning + practical usage:
    SMI_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.
    SMI_SIGNAL_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.
    SMI_HIST_5_20_5:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMI_5_20_5', 'SMI_SIGNAL_5_20_5', 'SMI_HIST_5_20_5']
    df[columns] = bta.smi_ergodic_indicator(df['close'])

    # Method 2: Named result and individual column access
    result = bta.smi_ergodic_indicator(df['close'])
    df['custom_SMI_5_20_5'] = result['SMI_5_20_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smi_ergodic_indicator(df['close']).add_prefix('smi_ergodic_indicator_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.smi_ergodic_indicator()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMI_5_20_5']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the smi_ergodic_indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the smi_ergodic_indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['smi_ergodic_indicator'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test() 
