"""Bamboo TA calculations for know sure thing."""

# -*- coding: utf-8 -*-
# know_sure_thing.py (refactored)
import pandas as pd
from bamboo_ta.utils import verify_series, get_offset, calculate_sma, finalize_dataframe


def know_sure_thing(
    close: pd.Series,
    roc1: int = 10,
    roc2: int = 15,
    roc3: int = 20,
    roc4: int = 30,
    sma1: int = 10,
    sma2: int = 10,
    sma3: int = 10,
    sma4: int = 15,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Know Sure Thing (KST)."""
    # Validate inputs
    min_period = max(roc4 + sma4 + signal, roc3 + sma3, roc2 + sma2, roc1 + sma1)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return

    # Calculate ROC (Rate of Change) for different periods
    def calculate_roc(series, length):
        return 100 * (series / series.shift(length) - 1)

    # Calculate ROC values
    roc_1 = calculate_roc(close, roc1)
    roc_2 = calculate_roc(close, roc2)
    roc_3 = calculate_roc(close, roc3)
    roc_4 = calculate_roc(close, roc4)

    # Calculate moving averages of ROC values using shared utility
    rocma1 = calculate_sma(roc_1, sma1)
    rocma2 = calculate_sma(roc_2, sma2)
    rocma3 = calculate_sma(roc_3, sma3)
    rocma4 = calculate_sma(roc_4, sma4)

    # Calculate KST (weighted sum)
    kst = 100 * (rocma1 + 2 * rocma2 + 3 * rocma3 + 4 * rocma4)

    # Calculate KST signal line
    kst_signal = calculate_sma(kst, signal)

    # Create result DataFrame
    result = pd.DataFrame({"KST": kst, "KST_SIGNAL": kst_signal})

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


know_sure_thing.__doc__ = """
Name:
    Know Sure Thing (KST)

Description:
    The Know Sure Thing (KST) is a momentum oscillator developed by Martin Pring.
            It is based on the Rate of Change (ROC) of different time periods, which are
            then smoothed and weighted to create a composite momentum indicator.

Formula:
    ROC(n) = 100 * (Close / Close[n] - 1)
            ROCMA1 = SMA(ROC(roc1), sma1)
            ROCMA2 = SMA(ROC(roc2), sma2)
            ROCMA3 = SMA(ROC(roc3), sma3)
            ROCMA4 = SMA(ROC(roc4), sma4)
            KST = 100 * (ROCMA1 + 2*ROCMA2 + 3*ROCMA3 + 4*ROCMA4)
            Signal = SMA(KST, signal)
            The KST uses four different ROC periods, each smoothed with SMA and weighted
            (1x, 2x, 3x, 4x). These weighted values are summed to create the KST line.
            Interpretation:
            - KST > 0: Bullish momentum
            - KST < 0: Bearish momentum
            - KST crossing above Signal: Buy signal
            - KST crossing below Signal: Sell signal
            - Divergences with price: Potential reversals

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.know_sure_thing. See Description and More
    info for background and references.

Availability:
    Leading missing rows on the default reference input: 44
    (KST); 52 (KST_SIGNAL).

Interpretation:
    Read KST alongside KST_SIGNAL on the same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - roc1 (int): Used in roc1 + sma1. Default is 10.
    - roc2 (int): Used in roc2 + sma2. Default is 15.
    - roc3 (int): Used in roc3 + sma3. Default is 20.
    - roc4 (int): Used in roc4 + sma4. Default is 30.
    - sma1 (int): Used in roc1 + sma1. Default is 10.
    - sma2 (int): Used in roc2 + sma2. Default is 10.
    - sma3 (int): Used in roc3 + sma3. Default is 10.
    - sma4 (int): Used in roc4 + sma4. Default is 15.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``KST``, ``KST_SIGNAL``.

Column meaning + practical usage:
    KST:
        Calculation in local variables: 100 * (rocma1 + 2 * rocma2 + 3 * rocma3 + 4 * rocma4)
    KST_SIGNAL:
        Calculation in local variables: calculate_sma(kst, signal)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['KST', 'KST_SIGNAL']
    df[columns] = bta.know_sure_thing(df['close'])

    # Method 2: Named result and individual column access
    result = bta.know_sure_thing(df['close'])
    df['custom_KST'] = result['KST']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.know_sure_thing(df['close']).add_prefix('know_sure_thing_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.know_sure_thing()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'KST']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("know_sure_thing", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/k/know-sure-thing-kst.asp
"""


def test():
    """
    Test function for the know_sure_thing indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the know_sure_thing indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["know_sure_thing"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
