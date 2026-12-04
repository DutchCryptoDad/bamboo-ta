# -*- coding: utf-8 -*-
# alligator_bands.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
    calculate_sma,
)


def alligator_bands(
    close: pd.Series,
    jaw_length: int = 13,
    teeth_length: int = 8,
    lips_length: int = 5,
    jaw_shift: int = 8,
    teeth_shift: int = 5,
    lips_shift: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Alligator Bands."""
    min_period = max(jaw_length, teeth_length, lips_length)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    jaw = calculate_sma(close, jaw_length).shift(jaw_shift)
    teeth = calculate_sma(close, teeth_length).shift(teeth_shift)
    lips = calculate_sma(close, lips_length).shift(lips_shift)

    columns = {
        "jaw": jaw,
        "teeth": teeth,
        "lips": lips,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(pd.DataFrame(columns), offset=offset, fillna=fillna)
    return result


alligator_bands.__doc__ = """
Name:
    Alligator Bands

Description:
    Alligator indicator bands (jaw/teeth/lips).

Parameters:
    - close (pandas.Series): Closing prices.
    - jaw_length (int): Controls the jaw length calculation. Default is 13.
    - teeth_length (int): Controls the teeth length calculation. Default is 8.
    - lips_length (int): Controls the lips length calculation. Default is 5.
    - jaw_shift (int): Controls the jaw shift calculation. Default is 8.
    - teeth_shift (int): Controls the teeth shift calculation. Default is 5.
    - lips_shift (int): Controls the lips shift calculation. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``jaw``, ``teeth``, ``lips``.

Column meaning + practical usage:
    jaw:
        Output component; interpret its level or state using the Description and Formula above.
    teeth:
        Output component; interpret its level or state using the Description and Formula above.
    lips:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['jaw', 'teeth', 'lips']
    df[columns] = bta.alligator_bands(df['close'])

    # Method 2: Named result and individual column access
    result = bta.alligator_bands(df['close'])
    df['custom_jaw'] = result['jaw']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.alligator_bands(df['close']).add_prefix('alligator_bands_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.alligator_bands()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'jaw']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the alligator_bands indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['alligator_bands'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
