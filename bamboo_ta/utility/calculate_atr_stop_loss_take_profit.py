"""Bamboo TA calculations for calculate atr stop loss take profit."""

# -*- coding: utf-8 -*-
# calculate_atr_stop_loss_take_profit.py
import numpy as np
import pandas as pd


def calculate_atr_stop_loss_take_profit(
    df: pd.DataFrame,
    signal_column: str = "signal",
    atr_column: str = "atr",
    atr_sl_mult: float = 1,
    atr_tp_mult: float = 2,
) -> pd.DataFrame:
    """Calculate ATR Stop-Loss and Take-Profit."""
    # Create a new column for advice_changed if it does not exist
    df["advice_changed"] = df[signal_column] != df[signal_column].shift(1)

    # Initialize new columns for take profit, stop loss, and buy price
    takeprofit = pd.Series(np.nan, index=df.index)
    stoploss = pd.Series(np.nan, index=df.index)
    buyprice = pd.Series(np.nan, index=df.index)

    # Logic for when the advice has changed and signal is 'buy'
    buy_mask = (df["advice_changed"]) & (df[signal_column] == "buy")
    takeprofit.loc[buy_mask] = df["close"][buy_mask] + (df[atr_column][buy_mask] * atr_tp_mult)
    stoploss.loc[buy_mask] = df["close"][buy_mask] - (df[atr_column][buy_mask] * atr_sl_mult)
    buyprice.loc[buy_mask] = df["close"][buy_mask]

    # Logic for carrying forward the previous values if the advice has not changed
    no_change_mask = ~df["advice_changed"]
    takeprofit.loc[no_change_mask] = takeprofit.shift(1)[no_change_mask]
    stoploss.loc[no_change_mask] = stoploss.shift(1)[no_change_mask]
    buyprice.loc[no_change_mask] = buyprice.shift(1)[no_change_mask]

    # Return the result as a DataFrame
    result_df = pd.DataFrame({"takeprofit": takeprofit, "stoploss": stoploss, "buyprice": buyprice})

    return result_df


calculate_atr_stop_loss_take_profit.__doc__ = """
Name:
    Calculate ATR Stop-Loss and Take-Profit

Description:
    This function calculates take-profit, stop-loss, and entry price levels based on the
        Average True Range (ATR) indicator and trading signals. The ATR is a volatility indicator
        that measures market volatility by decomposing the entire range of an asset price for
        a specific period.
        The function identifies when a trade signal changes (e.g., from neutral to buy) and
        calculates appropriate risk management levels based on the current ATR value. It uses
        configurable multipliers to determine the distance from entry for stop-loss and take-profit.

        Using ATR for stop-loss and take-profit placement is a common volatility-based risk
        management technique. The ATR helps adapt these levels to current market conditions:
        - In volatile markets, the ATR increases, resulting in wider stops to avoid premature exits
        - In calm markets, the ATR decreases, allowing for tighter stops to lock in profits

Sources:
    Bamboo TA implementation in bamboo_ta.utility.calculate_atr_stop_loss_take_profit. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    df['advice_changed'] = df[signal_column] != df[signal_column].shift(1)
    takeprofit = pd.Series(np.nan, index=df.index)
    stoploss = pd.Series(np.nan, index=df.index)
    buyprice = pd.Series(np.nan, index=df.index)
    takeprofit.loc[buy_mask] = df['close'][buy_mask] + df[atr_column][buy_mask] * atr_tp_mult
    stoploss.loc[buy_mask] = df['close'][buy_mask] - df[atr_column][buy_mask] * atr_sl_mult
    takeprofit.loc[no_change_mask] = takeprofit.shift(1)[no_change_mask]
    stoploss.loc[no_change_mask] = stoploss.shift(1)[no_change_mask]

Availability:
    Leading missing rows on the default reference input: 0
    (takeprofit, stoploss, buyprice).

Interpretation:
    Read takeprofit alongside stoploss on the same row. The individual fields are described
    below.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - signal_column (str): Column containing the input signals. Default is 'signal'.
    - atr_column (str): Used in df[atr_column][buy_mask] * atr_tp_mult. Default is 'atr'.
    - atr_sl_mult (float): Used in df[atr_column][buy_mask] * atr_sl_mult. Default is 1.
    - atr_tp_mult (float): Used in df[atr_column][buy_mask] * atr_tp_mult. Default is 2.

Returns:
    pandas.DataFrame: Columns ``takeprofit``, ``stoploss``, and ``buyprice``.

Column meaning + practical usage:
    takeprofit:
        ATR-adjusted profit target set when a new buy signal appears.
    stoploss:
        ATR-adjusted protective stop set when a new buy signal appears.
    buyprice:
        Closing price recorded when a new buy signal appears.

Examples:
    import bamboo_ta as bta
    import numpy as np
    import pandas as pd
    working = df.copy()
    working['atr'] = (working['high'] - working['low']).rolling(14).mean()
    working['signal'] = np.where(working['close'].diff() >= 0, 'buy', 'sell')

    # Method 1: Direct multi-column assignment
    columns = ['takeprofit', 'stoploss', 'buyprice']
    df[columns] = bta.calculate_atr_stop_loss_take_profit(working)

    # Method 2: Named result and individual column access
    result = bta.calculate_atr_stop_loss_take_profit(working)
    df['custom_takeprofit'] = result['takeprofit']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.calculate_atr_stop_loss_take_profit(working).add_prefix('calculate_atr_stop_loss_take_profit_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'takeprofit']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.calculate_atr_stop_loss_take_profit(df=working)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("calculate_atr_stop_loss_take_profit", alias="feature", df=working)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the calculate_atr_stop_loss_take_profit indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the calculate_atr_stop_loss_take_profit indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["calculate_atr_stop_loss_take_profit"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
