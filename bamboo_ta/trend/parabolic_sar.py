"""Bamboo TA calculations for parabolic sar."""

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
    sar = (
        (close.iloc[0] if use_close and close is not None else high.iloc[0])
        if falling
        else (close.iloc[0] if use_close and close is not None else low.iloc[0])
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

Sources:
    Bamboo TA implementation in bamboo_ta.trend.parabolic_sar. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    initial_af = float(initial_af) if initial_af > 0 else 0.02
    af_step = float(af_step) if af_step > 0 else 0.02
    max_af = float(max_af) if max_af > 0 else 0.2
    falling = low.iloc[0] - low.iloc[1] > high.iloc[1] - high.iloc[0]
    high_values = high.to_numpy()
    low_values = low.to_numpy()
    sar_val = sar + af * (ep - sar)
    sar_val = max(sar_val, high_values[i - 1])

Availability:
    Leading missing rows on the default reference input: 0
    (psar_long, psar_af, psar_reversal); 10 (psar_short).

Interpretation:
    Read psar_long alongside psar_short on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series | None): Closing prices. Default is None.
    - initial_af (float): Used in initial_af > 0. Default is 0.02.
    - af_step (float): Used in af_step > 0. Default is 0.02.
    - max_af (float): Used in max_af > 0. Default is 0.2.
    - use_close (bool): Enable the use close option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``psar_long``, ``psar_short``, ``psar_af``, ``psar_reversal``.

Column meaning + practical usage:
    psar_long:
        Calculation in local variables: pd.Series(psar_long, index=high.index)
    psar_short:
        Calculation in local variables: pd.Series(psar_short, index=high.index)
    psar_af:
        Calculation in local variables: pd.Series(psar_af, index=high.index)
    psar_reversal:
        Calculation in local variables: pd.Series(psar_reversal, index=high.index)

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

    # Method 4: Call through the pandas accessor
    result = df.bta.parabolic_sar()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("parabolic_sar", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the parabolic_sar indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["parabolic_sar"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
