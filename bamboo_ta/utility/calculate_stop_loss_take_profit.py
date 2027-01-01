"""Bamboo TA calculations for calculate stop loss take profit."""

# -*- coding: utf-8 -*-
# calculate_stop_loss_take_profit.py
import numpy as np
import pandas as pd


def calculate_stop_loss_take_profit(
    df: pd.DataFrame,
    signal_column: str = "trade_signal",
    long_trade_signal: str = "long_trade",
    short_trade_signal: str = "short_trade",
    no_trade_signal: str = "no_trade",
    lookback_period: int = 5,
    long_reward_ratio: float = 2,
    short_reward_ratio: float = 2,
    buffer: float = 0.0,
) -> pd.DataFrame:
    """Calculate Stop-Loss and Take-Profit."""
    stop_loss = []
    take_profit = []
    entry_price = []
    exit_reason = []

    current_signal = None
    current_stop_loss = None
    current_take_profit = None
    current_entry_price = None

    # Include the signal candle and the preceding lookback bars.
    if lookback_period < 0:
        raise ValueError("lookback_period must be non-negative")
    window = lookback_period + 1
    lowest = df["low"].rolling(window, min_periods=1).min().to_numpy()
    highest = df["high"].rolling(window, min_periods=1).max().to_numpy()
    signals = df[signal_column].to_numpy()
    closes = df["close"].to_numpy()
    for i, (signal, price) in enumerate(zip(signals, closes)):
        if signal == long_trade_signal:
            if current_signal != long_trade_signal:  # New long trade signal
                lowest_low = lowest[i]
                stop_loss_price = lowest_low - buffer
                current_entry_price = price
                risk = current_entry_price - stop_loss_price
                take_profit_price = current_entry_price + risk * long_reward_ratio

                current_stop_loss = stop_loss_price
                current_take_profit = take_profit_price
                current_signal = long_trade_signal

            stop_loss.append(float(current_stop_loss) if current_stop_loss is not None else np.nan)
            take_profit.append(
                float(current_take_profit) if current_take_profit is not None else np.nan
            )
            entry_price.append(
                float(current_entry_price) if current_entry_price is not None else np.nan
            )

            # Determine exit reason
            if price < current_stop_loss:
                exit_reason.append("stop_loss_exit")
            elif price > current_take_profit:
                exit_reason.append("take_profit_hit")
            else:
                exit_reason.append("")

        elif signal == short_trade_signal:
            if current_signal != short_trade_signal:  # New short trade signal
                highest_high = highest[i]
                stop_loss_price = highest_high + buffer
                current_entry_price = price
                risk = stop_loss_price - current_entry_price
                take_profit_price = current_entry_price - risk * short_reward_ratio

                current_stop_loss = stop_loss_price
                current_take_profit = take_profit_price
                current_signal = short_trade_signal

            stop_loss.append(float(current_stop_loss) if current_stop_loss is not None else np.nan)
            take_profit.append(
                float(current_take_profit) if current_take_profit is not None else np.nan
            )
            entry_price.append(
                float(current_entry_price) if current_entry_price is not None else np.nan
            )

            # Determine exit reason
            if price > current_stop_loss:
                exit_reason.append("stop_loss_exit")
            elif price < current_take_profit:
                exit_reason.append("take_profit_hit")
            else:
                exit_reason.append("")

        elif signal == no_trade_signal:
            # No trade signal, reset values
            current_signal = None
            current_stop_loss = None
            current_take_profit = None
            current_entry_price = None
            stop_loss.append(np.nan)
            take_profit.append(np.nan)
            entry_price.append(np.nan)
            exit_reason.append("trade_signal_lost")

    # Create a new DataFrame with only the calculated columns
    result_df = pd.DataFrame(
        {
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "entry_price": entry_price,
            "exit_reason": exit_reason,
        },
        index=df.index,
    )

    return result_df


calculate_stop_loss_take_profit.__doc__ = """
Name:
    Calculate Stop-Loss and Take-Profit

Description:
    This function calculates dynamic stop-loss and take-profit levels based on recent price action
        and customizable trade signals. It implements a swing-based risk management approach that
        uses the lowest low (for long trades) or highest high (for short trades) within a lookback
        period to establish stop-loss levels. Take-profit levels are then calculated based on
        configurable reward-to-risk ratios.
        The function also tracks the status of trades, identifying when stop-loss or take-profit
        levels have been hit, and provides exit reason information.

        This implementation follows a common risk management practice in trading:
        - For long trades: Stop-loss is placed below a recent swing low
        - For short trades: Stop-loss is placed above a recent swing high
        - Take-profit is calculated as a multiple of the risk (the distance to stop-loss)
        This approach adapts to market conditions by using actual price swings rather than
        fixed percentages or arbitrary levels.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.calculate_stop_loss_take_profit. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    lowest = df['low'].rolling(window, min_periods=1).min().to_numpy()
    highest = df['high'].rolling(window, min_periods=1).max().to_numpy()
    signals = df[signal_column].to_numpy()
    closes = df['close'].to_numpy()
    stop_loss_price = lowest_low - buffer
    risk = current_entry_price - stop_loss_price
    take_profit_price = current_entry_price + risk * long_reward_ratio
    stop_loss_price = highest_high + buffer

Availability:
    Leading missing rows on the default reference input: 0
    (stop_loss, take_profit, entry_price, exit_reason).

Interpretation:
    Read stop_loss alongside take_profit on the same row. The individual fields are described
    below.

Parameters:
    - df (pandas.DataFrame): Input DataFrame containing the columns described above.
    - signal_column (str): Column containing the input signals. Default is 'trade_signal'.
    - long_trade_signal (str): Used in signal == long_trade_signal. Default is 'long_trade'.
    - short_trade_signal (str): Used in signal == short_trade_signal. Default is 'short_trade'.
    - no_trade_signal (str): Used in signal == no_trade_signal. Default is 'no_trade'.
    - lookback_period (int): LOOKBACK window in bars. Default is 5.
    - long_reward_ratio (float): Used in risk * long_reward_ratio. Default is 2.
    - short_reward_ratio (float): Used in risk * short_reward_ratio. Default is 2.
    - buffer (float): Used in lowest_low - buffer. Default is 0.0.

Returns:
    pd.DataFrame: Columns ``stop_loss``, ``take_profit``, ``entry_price``, ``exit_reason``.

Column meaning + practical usage:
    stop_loss:
        Stop price calculated for the trade direction and entry price.
    take_profit:
        Target price for the trade direction and configured profit fraction.
    entry_price:
        Reference price used to calculate both exit levels.
    exit_reason:
        Exit condition recorded for this observation, or an empty string when neither fires.

Examples:
    import bamboo_ta as bta
    import pandas as pd
    working_df = df.reset_index(drop=True)
    working_df['trade_signal'] = 'no_trade'
    working_df.loc[10, 'trade_signal'] = 'long_trade'
    columns = ['stop_loss', 'take_profit', 'entry_price', 'exit_reason']

    # Method 1: Return the standalone analysis table
    result = bta.calculate_stop_loss_take_profit(working_df)

    # Method 2: Access an individual output
    result = bta.calculate_stop_loss_take_profit(working_df)
    primary = result['stop_loss']
    print(primary.tail())

    # Practical usage: keep the differently shaped result separate from OHLCV data
    analysis_table = result.copy()

    # Method 3: Call through the pandas accessor
    result = df.bta.calculate_stop_loss_take_profit(df=working_df)

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("calculate_stop_loss_take_profit", alias="feature", df=working_df)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the calculate_stop_loss_take_profit indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the calculate_stop_loss_take_profit indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["calculate_stop_loss_take_profit"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
