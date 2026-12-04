# -*- coding: utf-8 -*-
# pump_dump_protection.py
import numpy as np
import pandas as pd


def pump_dump_protection(
    df: pd.DataFrame,
    rsi_period: int = 14,
    short_volume_window: int = 4,
    long_volume_window: int = 48,
    volume_warn_threshold: float = 5.0,
) -> pd.DataFrame:
    """Pump and Dump Protection."""
    df_copy = df.copy()

    # Calculate RSI
    delta = df_copy["close"].diff()
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    avg_gain = pd.Series(gain).rolling(window=rsi_period).mean()
    avg_loss = pd.Series(loss).rolling(window=rsi_period).mean()
    rs = avg_gain / avg_loss
    df_copy.loc[:, "rsi"] = 100 - (100 / (1 + rs))

    # Calculate rolling volume means
    df_copy.loc[:, "volume_mean_short"] = df_copy["volume"].rolling(short_volume_window).mean()
    df_copy.loc[:, "volume_mean_long"] = df_copy["volume"].rolling(long_volume_window).mean()

    # Calculate volume change percentage
    df_copy.loc[:, "volume_change_percentage"] = (
        df_copy["volume_mean_short"] / df_copy["volume_mean_long"]
    )

    # Abnormal volume spike detection
    df_copy.loc[:, "pnd_volume_warn"] = np.where(
        (
            df_copy["volume_mean_short"] / df_copy["volume_mean_long"]
            > volume_warn_threshold
        ),
        -1,
        0,
    )

    return df_copy[
        [
            "volume_mean_short",
            "volume_mean_long",
            "volume_change_percentage",
            "rsi",
            "pnd_volume_warn",
        ]
    ]


pump_dump_protection.__doc__ = """
Name:
    Pump and Dump Protection

Description:
    This indicator helps detect potential pump-and-dump schemes in cryptocurrency markets
        by monitoring abnormal volume activity and rapid price movements. It calculates several
        metrics including short and long-term volume averages, the relative change in volume,
        and the RSI to identify suspicious market behavior.
        Pump-and-dump schemes typically involve artificially inflating an asset's price through
        false recommendations and heavy volume (the "pump") followed by selling off shares at
        the higher price (the "dump"). This indicator can help traders avoid being caught in
        such manipulative schemes.

        Key warning signs that this indicator identifies:
        - Abnormal increases in trading volume (compared to recent history)
        - Extreme RSI values indicating overbought conditions
        - Sudden, dramatic price increases with volume spikes
        When the indicator detects these conditions, it sets the 'pnd_volume_warn' flag to -1,
        suggesting caution and potential manipulation in the market.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - rsi_period (int): Controls the rsi period calculation. Default is 14.
    - short_volume_window (int): Controls the short volume window calculation. Default is 4.
    - long_volume_window (int): Controls the long volume window calculation. Default is 48.
    - volume_warn_threshold (float): Controls the volume warn threshold calculation. Default is 5.0.

Returns:
    pd.DataFrame: Columns ``volume_mean_short``, ``volume_mean_long``, ``volume_change_percentage``, ``rsi``, ``pnd_volume_warn``.

Column meaning + practical usage:
    volume_mean_short:
        Output component; interpret its level or state using the Description and Formula above.
    volume_mean_long:
        Output component; interpret its level or state using the Description and Formula above.
    volume_change_percentage:
        Output component; interpret its level or state using the Description and Formula above.
    rsi:
        Output component; interpret its level or state using the Description and Formula above.
    pnd_volume_warn:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['volume_mean_short', 'volume_mean_long', 'volume_change_percentage', 'rsi', 'pnd_volume_warn']
    df[columns] = bta.pump_dump_protection(df)

    # Method 2: Named result and individual column access
    result = bta.pump_dump_protection(df)
    df['custom_volume_mean_short'] = result['volume_mean_short']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pump_dump_protection(df).add_prefix('pump_dump_protection_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'volume_mean_short']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """
    Test function for the pump_dump_protection indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the pump_dump_protection indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()['pump_dump_protection'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
