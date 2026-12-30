"""Bamboo TA calculations for triple exponential average."""

# -*- coding: utf-8 -*-
# triple_exponential_average.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def triple_exponential_average(
    close: pd.Series,
    length: int = 30,
    signal: int = 9,
    scalar: float = 100,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Triple Exponential Average."""
    min_period = length + signal
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    ema1 = close.ewm(span=length, adjust=False).mean()
    ema2 = ema1.ewm(span=length, adjust=False).mean()
    ema3 = ema2.ewm(span=length, adjust=False).mean()

    trix = scalar * ema3.pct_change(drift)
    trix_signal = trix.rolling(window=signal).mean()

    columns = {
        f"TRIX_{length}_{signal}_{drift}": trix,
        f"TRIX_SIGNAL_{length}_{signal}_{drift}": trix_signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


triple_exponential_average.__doc__ = """
Name:
    Triple Exponential Average

Description:
    Triple Exponential Average (TRIX) Indicator

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.triple_exponential_average. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = length + signal
    ema1 = close.ewm(span=length, adjust=False).mean()
    ema2 = ema1.ewm(span=length, adjust=False).mean()
    ema3 = ema2.ewm(span=length, adjust=False).mean()
    trix = scalar * ema3.pct_change(drift)
    trix_signal = trix.rolling(window=signal).mean()

Availability:
    Leading missing rows on the default reference input: 1
    (TRIX_30_9_1); 9 (TRIX_SIGNAL_30_9_1).

Interpretation:
    Read TRIX_30_9_1 alongside TRIX_SIGNAL_30_9_1 on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TRIX_30_9_1``, ``TRIX_SIGNAL_30_9_1``.

Column meaning + practical usage:
    TRIX_30_9_1:
        TRIX (Triple Exponential Average). Access this field with result['TRIX_30_9_1'].
    TRIX_SIGNAL_30_9_1:
        TRIX SIGNAL (Triple Exponential Average). Access this field with
        result['TRIX_SIGNAL_30_9_1'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TRIX_30_9_1', 'TRIX_SIGNAL_30_9_1']
    df[columns] = bta.triple_exponential_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.triple_exponential_average(df['close'])
    df['custom_TRIX_30_9_1'] = result['TRIX_30_9_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.triple_exponential_average(df['close']).add_prefix('triple_exponential_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.triple_exponential_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TRIX_30_9_1']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_exponential_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the triple_exponential_average indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the triple_exponential_average indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["triple_exponential_average"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
