"""Bamboo TA calculations for stochastic momentum index."""

# -*- coding: utf-8 -*-
# stochastic_momentum_index.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def stochastic_momentum_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    k_length: int = 9,
    d_length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Stochastic Momentum Index (SMI)."""
    min_period = max(k_length, d_length)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    ll = low.rolling(window=k_length).min()
    hh = high.rolling(window=k_length).max()

    diff = hh - ll
    rdiff = close - (hh + ll) / 2

    avgrel = rdiff.ewm(span=d_length).mean().ewm(span=d_length).mean()
    avgdiff = diff.ewm(span=d_length).mean().ewm(span=d_length).mean()

    smi = np.where(avgdiff != 0, (avgrel / (avgdiff / 2) * 100), 0.0)
    smi_series = pd.Series(smi, index=close.index)

    columns = {
        f"SMI_{k_length}_{d_length}": smi_series,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


stochastic_momentum_index.__doc__ = """
Name:
    Stochastic Momentum Index (SMI)

Description:
    The Stochastic Momentum Index refines the classic stochastic oscillator by
        measuring the distance of the close relative to the midpoint of the recent
        high-low range, then double-smoothing both numerator and denominator to
        reduce noise. Values oscillate between -100 and +100.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.stochastic_momentum_index. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(k_length, d_length)
    ll = low.rolling(window=k_length).min()
    hh = high.rolling(window=k_length).max()
    diff = hh - ll
    rdiff = close - (hh + ll) / 2
    avgrel = rdiff.ewm(span=d_length).mean().ewm(span=d_length).mean()
    avgdiff = diff.ewm(span=d_length).mean().ewm(span=d_length).mean()
    smi = np.where(avgdiff != 0, avgrel / (avgdiff / 2) * 100, 0.0)

Availability:
    Leading missing rows on the default reference input: 8
    (SMI_9_3).

Interpretation:
    Use SMI_9_3 as the Stochastic Momentum Index (SMI) output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - k_length (int): K window in bars. Default is 9.
    - d_length (int): D window in bars. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMI_9_3``.

Column meaning + practical usage:
    SMI_9_3:
        Use SMI_9_3 as the Stochastic Momentum Index (SMI) output. Compare consecutive valid
        observations on the original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMI_9_3']
    df[columns] = bta.stochastic_momentum_index(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_momentum_index(df['high'], df['low'], df['close'])
    df['custom_SMI_9_3'] = result['SMI_9_3']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_momentum_index(df['high'], df['low'], df['close']).add_prefix('stochastic_momentum_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMI_9_3']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.stochastic_momentum_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_momentum_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the stochastic_momentum_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the stochastic_momentum_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["stochastic_momentum_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
