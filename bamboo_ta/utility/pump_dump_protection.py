"""Bamboo TA calculations for pump dump protection."""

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
    avg_gain = pd.Series(gain, index=df_copy.index).rolling(window=rsi_period).mean()
    avg_loss = pd.Series(loss, index=df_copy.index).rolling(window=rsi_period).mean()
    rs = avg_gain / avg_loss
    df_copy.loc[:, "rsi"] = 100 - (100 / (1 + rs))

    # Calculate rolling volume means
    df_copy.loc[:, "volume_mean_short"] = df_copy["volume"].rolling(short_volume_window).mean()
    df_copy.loc[:, "volume_mean_long"] = df_copy["volume"].rolling(long_volume_window).mean()

    # The public column name is historical. Its value is a ratio, not a percent.
    ratio = df_copy["volume_mean_short"] / df_copy["volume_mean_long"]
    df_copy.loc[:, "volume_change_percentage"] = ratio
    df_copy.loc[:, "pnd_volume_warn"] = np.where(ratio > volume_warn_threshold, -1, 0)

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
    Calculates rolling volume means and a separate RSI for each input row.
        The warning depends only on the short-to-long volume ratio. The RSI
        uses simple rolling means of gains and losses, counting the first
        change as zero. It does not participate in the warning condition.
        The input index and row order are preserved, including repeated labels.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.pump_dump_protection. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    delta = df_copy['close'].diff()
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    avg_gain = pd.Series(gain, index=df_copy.index).rolling(window=rsi_period).mean()
    avg_loss = pd.Series(loss, index=df_copy.index).rolling(window=rsi_period).mean()
    rs = avg_gain / avg_loss
    df_copy.loc[:, 'rsi'] = 100 - 100 / (1 + rs)
    df_copy.loc[:, 'volume_mean_short'] = df_copy['volume'].rolling(short_volume_window).mean()

Availability:
    Leading missing rows on the default reference input: 3
    (volume_mean_short); 47 (volume_mean_long, volume_change_percentage); 13 (rsi); 0
    (pnd_volume_warn).

Interpretation:
    Read volume_mean_short alongside volume_mean_long on the same row. The individual fields
    are described below.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - rsi_period (int): RSI window in bars. Default is 14.
    - short_volume_window (int): Used in df_copy['volume'].rolling(short_volume_window). Default is 4.
    - long_volume_window (int): Used in df_copy['volume'].rolling(long_volume_window). Default is 48.
    - volume_warn_threshold (float): Used in ratio > volume_warn_threshold. Default is 5.0.

Returns:
    pd.DataFrame: Columns ``volume_mean_short``, ``volume_mean_long``, ``volume_change_percentage``, ``rsi``, ``pnd_volume_warn``.

Column meaning + practical usage:
    volume_mean_short:
        Mean volume over the short window.
    volume_mean_long:
        Mean volume over the long window.
    volume_change_percentage:
        Short mean divided by long mean. A value of 2 means twice the long mean.
    rsi:
        Simple rolling RSI. A window with no gains or losses yields NaN.
    pnd_volume_warn:
        Returns -1 when the ratio exceeds volume_warn_threshold, otherwise 0.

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

    # Method 4: Call through the pandas accessor
    result = df.bta.pump_dump_protection(df=df)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pump_dump_protection", alias="feature", df=df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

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
        test_indicator(globals()["pump_dump_protection"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
