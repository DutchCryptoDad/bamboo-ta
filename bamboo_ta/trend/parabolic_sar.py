# -*- coding: utf-8 -*-
# parabolic_sar.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def parabolic_sar(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series | None = None,
    *,
    initial_af: float = 0.02,
    af_step: float = 0.02,
    max_af: float = 0.2,
    use_close: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Parabolic Stop and Reverse (PSAR)."""
    high = verify_series(high, 2)
    low = verify_series(low, 2)
    close = verify_series(close if use_close else high, 1)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    initial_af = float(initial_af) if initial_af > 0 else 0.02
    af_step = float(af_step) if af_step > 0 else 0.02
    max_af = float(max_af) if max_af > 0 else 0.2

    length = len(high)
    psar_long = np.full(length, np.nan)
    psar_short = np.full(length, np.nan)
    psar_af = np.full(length, np.nan)
    psar_reversal = np.zeros(length)

    falling = (low.iloc[0] - low.iloc[1]) > (high.iloc[1] - high.iloc[0])
    sar = (close.iloc[0] if use_close and close is not None else high.iloc[0]) if falling else (
        close.iloc[0] if use_close and close is not None else low.iloc[0]
    )
    ep = low.iloc[0] if falling else high.iloc[0]
    af = initial_af
    psar_af[0] = af
    (psar_short if falling else psar_long)[0] = sar

    high_values = high.to_numpy()
    low_values = low.to_numpy()
    for i in range(1, length):
        high_val = high_values[i]
        low_val = low_values[i]

        sar_val = sar + af * (ep - sar)

        if falling:
            sar_val = max(sar_val, high_values[i - 1])
            if i >= 2:
                sar_val = max(sar_val, high_values[i - 2])
            reverse = high_val > sar_val
            if low_val < ep:
                ep = low_val
                af = min(af + af_step, max_af)
        else:
            sar_val = min(sar_val, low_values[i - 1])
            if i >= 2:
                sar_val = min(sar_val, low_values[i - 2])
            reverse = low_val < sar_val
            if high_val > ep:
                ep = high_val
                af = min(af + af_step, max_af)

        if reverse:
            sar_val = ep
            af = initial_af
            falling = not falling
            ep = low_val if falling else high_val
            psar_reversal[i] = 1

        sar = sar_val
        psar_af[i] = af
        if falling:
            psar_short[i] = sar
        else:
            psar_long[i] = sar

    columns = {
        "psar_long": pd.Series(psar_long, index=high.index),
        "psar_short": pd.Series(psar_short, index=high.index),
        "psar_af": pd.Series(psar_af, index=high.index),
        "psar_reversal": pd.Series(psar_reversal, index=high.index),
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


parabolic_sar.__doc__ = """
Name:
    Parabolic Stop and Reverse (PSAR)

Description:
    Wilder's PSAR implementation producing long/short SAR values, current acceleration factor,
        and a binary reversal flag.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series | None): Closing prices. Default is None.
    - initial_af (float): Controls the initial af calculation. Default is 0.02.
    - af_step (float): Controls the af step calculation. Default is 0.02.
    - max_af (float): Controls the max af calculation. Default is 0.2.
    - use_close (bool): Controls the use close calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``psar_long``, ``psar_short``, ``psar_af``, ``psar_reversal``.

Column meaning + practical usage:
    psar_long:
        Output component; interpret its level or state using the Description and Formula above.
    psar_short:
        Output component; interpret its level or state using the Description and Formula above.
    psar_af:
        Output component; interpret its level or state using the Description and Formula above.
    psar_reversal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['psar_long', 'psar_short', 'psar_af', 'psar_reversal']
    df[columns] = bta.parabolic_sar(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.parabolic_sar(df['high'], df['low'])
    df['custom_psar_long'] = result['psar_long']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.parabolic_sar(df['high'], df['low']).add_prefix('parabolic_sar_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'psar_long']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the parabolic_sar indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['parabolic_sar'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
