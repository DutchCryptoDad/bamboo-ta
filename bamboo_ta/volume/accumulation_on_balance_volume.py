# -*- coding: utf-8 -*-
# accumulation_on_balance_volume.py (refactored)

import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def accumulation_on_balance_volume(
    close: pd.Series,
    volume: pd.Series,
    fast_length: int = 4,
    slow_length: int = 12,
    max_lookback: int = 2,
    min_lookback: int = 2,
    ma_type: str = "EMA",
    run_length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Accumulation On Balance Volume (AOBV)."""
    min_period = max(slow_length, max_lookback, run_length) + 1
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    fast_length = int(fast_length) if fast_length > 0 else 4
    slow_length = int(slow_length) if slow_length > 0 else 12
    max_lookback = int(max_lookback) if max_lookback > 0 else 2
    min_lookback = int(min_lookback) if min_lookback > 0 else 2
    run_length = int(run_length) if run_length > 0 else 2

    if slow_length < fast_length:
        fast_length, slow_length = slow_length, fast_length

    change = close.diff()
    obv = np.where(
        change > 0,
        volume,
        np.where(change < 0, -volume, 0),
    )
    obv = pd.Series(obv, index=close.index).cumsum()

    if ma_type.upper() == "EMA":
        obv_fast = obv.ewm(span=fast_length, adjust=False).mean()
        obv_slow = obv.ewm(span=slow_length, adjust=False).mean()
    elif ma_type.upper() == "SMA":
        obv_fast = obv.rolling(window=fast_length).mean()
        obv_slow = obv.rolling(window=slow_length).mean()
    else:
        raise ValueError(f"Invalid ma_type: {ma_type}. Use 'EMA' or 'SMA'.")

    obv_min = obv.rolling(window=min_lookback).min()
    obv_max = obv.rolling(window=max_lookback).max()

    long_condition = (obv_fast > obv_slow).astype(int)
    short_condition = (obv_fast < obv_slow).astype(int)

    rolling_long = (
        long_condition.rolling(window=run_length)
        .apply(lambda x: 1 if np.all(x == 1) else 0, raw=True)
        .fillna(0)
        .astype(int)
    )
    rolling_short = (
        short_condition.rolling(window=run_length)
        .apply(lambda x: 1 if np.all(x == 1) else 0, raw=True)
        .fillna(0)
        .astype(int)
    )

    columns = {
        "obv": obv,
        "obv_min": obv_min,
        "obv_max": obv_max,
        "obv_fast": obv_fast,
        "obv_slow": obv_slow,
        "obv_long_run": rolling_long,
        "obv_short_run": rolling_short,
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


accumulation_on_balance_volume.__doc__ = """
Name:
    Accumulation On Balance Volume (AOBV)

Description:
    The Accumulation On Balance Volume (AOBV) is an enhanced version of the classic
        On Balance Volume (OBV) indicator. It uses multiple moving averages of the OBV
        to generate trading signals based on the relationship between these averages.
        This indicator also incorporates min/max values over specified lookback periods,
        as well as 'run' signals that indicate when the fast MA has been consistently above
        (long run) or below (short run) the slow MA for a specified number of periods.

        https://www.investopedia.com/terms/o/onbalancevolume.asp
        https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - fast_length (int): Controls the fast length calculation. Default is 4.
    - slow_length (int): Controls the slow length calculation. Default is 12.
    - max_lookback (int): Controls the max lookback calculation. Default is 2.
    - min_lookback (int): Controls the min lookback calculation. Default is 2.
    - ma_type (str): Controls the ma type calculation. Default is 'EMA'.
    - run_length (int): Controls the run length calculation. Default is 2.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``obv``, ``obv_min``, ``obv_max``, ``obv_fast``, ``obv_slow``, ``obv_long_run``, ``obv_short_run``.

Column meaning + practical usage:
    obv:
        Output component; interpret its level or state using the Description and Formula above.
    obv_min:
        Output component; interpret its level or state using the Description and Formula above.
    obv_max:
        Output component; interpret its level or state using the Description and Formula above.
    obv_fast:
        Output component; interpret its level or state using the Description and Formula above.
    obv_slow:
        Output component; interpret its level or state using the Description and Formula above.
    obv_long_run:
        Output component; interpret its level or state using the Description and Formula above.
    obv_short_run:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Return the standalone analysis table
    result = bta.accumulation_on_balance_volume(df['close'], df['volume'])

    # Method 2: Access an individual output
    result = bta.accumulation_on_balance_volume(df['close'], df['volume'])
    primary = result['obv']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

More info:
    https://www.investopedia.com/terms/o/onbalancevolume.asp
    https://school.stockcharts.com/doku.php?id=technical_indicators:on_balance_volume_obv
"""

def test():
    """
    Test function for the accumulation_on_balance_volume indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the accumulation_on_balance_volume indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['accumulation_on_balance_volume'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
