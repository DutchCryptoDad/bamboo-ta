# -*- coding: utf-8 -*-
# relative_volume.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def relative_volume(
    volume: pd.Series,
    window: int = 24,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Relative Volume."""
    min_period = window
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if volume is None:
        return None

    original_index = volume.index
    volume = volume.reset_index(drop=True)

    volume_sma = volume.rolling(window=window).mean()
    rvol = volume / volume_sma

    name = "rvol"
    if prefix:
        name = f"{prefix}_{name}"
    rvol.name = name
    rvol.index = original_index

    fill_value = resolve_fillna(fillna)
    rvol = apply_offset_and_fill(rvol, offset=offset, fillna=fill_value)
    return rvol


relative_volume.__doc__ = """
Name:
    Relative Volume

Description:
    Relative Volume

Parameters:
    - volume (pandas.Series): Traded volume.
    - window (int): Controls the window calculation. Default is 24.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rvol``.

Column meaning + practical usage:
    rvol:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rvol'] = bta.relative_volume(df['volume'])

    # Method 2: Named result and custom column
    result = bta.relative_volume(df['volume'])
    df['custom_relative_volume'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_volume(df['volume']).rename('relative_volume_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rvol']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for relative_volume."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['relative_volume'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as err:
        print(f"Error during testing: {err}")


if __name__ == "__main__":
    test()
