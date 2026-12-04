# -*- coding: utf-8 -*-
# williams_vix_fix.py

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def williams_vix_fix(
    high: pd.Series,
    low: pd.Series,
    vix_length: int = 22,
    mult: float = 2.0,
    bbl: int = 20,
    ph: float = 0.85,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Williams VIX Fix."""
    min_period = max(vix_length, bbl)
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    highest_high = high.rolling(window=vix_length).max()
    wvf = ((highest_high - low) / highest_high) * 100
    wvf_sma = wvf.rolling(window=bbl).mean()
    wvf_stdev = wvf.rolling(window=bbl).std()

    upper_band = wvf_sma + (mult * wvf_stdev)
    lower_band = wvf_sma - (mult * wvf_stdev)
    range_high = wvf.rolling(window=bbl).max() * ph

    vix_signal = ((wvf >= upper_band) | (wvf >= range_high)).astype(int)
    green_flash = ((vix_signal == 1) & (vix_signal.shift(1) == 0)).astype(int)

    result = pd.DataFrame(
        {
            "williams_vix_fix": wvf,
            "williams_vix_fix_upper_band": upper_band,
            "williams_vix_fix_lower_band": lower_band,
            "williams_vix_fix_mid_line": wvf_sma,
            "williams_vix_fix_range_high": range_high,
            "williams_vix_fix_signal": vix_signal,
            "williams_vix_fix_green_flash": green_flash,
        }
    )

    if prefix:
        result.columns = [f"{prefix}_{col}" for col in result.columns]

    return finalize_dataframe(result, offset=offset, fillna=fillna)


williams_vix_fix.__doc__ = """
Name:
    Williams VIX Fix

Description:
    The Williams VIX Fix indicator, developed by Larry Williams, measures market volatility
        and identifies potential market bottoms when volatility spikes indicate oversold conditions.
        The indicator calculates the percentage difference between the highest high over a
        specified period and the current low, relative to the highest high. This creates
        a volatility measure that spikes during market stress and can signal potential
        reversal points.
        The indicator includes:
        - Williams VIX Fix: The main volatility measure
        - Midline: Upper band (mean + standard deviation)
        - Lower Band: Lower band (mean - standard deviation)
        - Signal: Binary signal when VIX exceeds thresholds
        - Green Flash: Signal for potential market bottoms

        https://www.tradingview.com/script/xqJvYkWE-Williams-VIX-Fix-Finds-Market-Bottoms/
        https://www.stockcharts.com/school/doku.php?id=chart_school:technical_indicators:williams_vix_fix_fix

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - vix_length (int): Controls the vix length calculation. Default is 22.
    - mult (float): Controls the mult calculation. Default is 2.0.
    - bbl (int): Controls the bbl calculation. Default is 20.
    - ph (float): Controls the ph calculation. Default is 0.85.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``williams_vix_fix``, ``williams_vix_fix_upper_band``, ``williams_vix_fix_lower_band``, ``williams_vix_fix_mid_line``, ``williams_vix_fix_range_high``, ``williams_vix_fix_signal``, ``williams_vix_fix_green_flash``.

Column meaning + practical usage:
    williams_vix_fix:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_upper_band:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_lower_band:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_mid_line:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_range_high:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_signal:
        Output component; interpret its level or state using the Description and Formula above.
    williams_vix_fix_green_flash:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['williams_vix_fix', 'williams_vix_fix_upper_band', 'williams_vix_fix_lower_band', 'williams_vix_fix_mid_line', 'williams_vix_fix_range_high', 'williams_vix_fix_signal', 'williams_vix_fix_green_flash']
    df[columns] = bta.williams_vix_fix(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.williams_vix_fix(df['high'], df['low'])
    df['custom_williams_vix_fix'] = result['williams_vix_fix']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.williams_vix_fix(df['high'], df['low']).add_prefix('williams_vix_fix_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.williams_vix_fix()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'williams_vix_fix_upper_band', 'williams_vix_fix_lower_band']].dropna()

More info:
    https://www.tradingview.com/script/xqJvYkWE-Williams-VIX-Fix-Finds-Market-Bottoms/
    https://www.stockcharts.com/school/doku.php?id=chart_school:technical_indicators:williams_vix_fix_fix
"""

def test():
    """
    Test function for the williams_vix_fix indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the williams_vix_fix indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['williams_vix_fix'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
