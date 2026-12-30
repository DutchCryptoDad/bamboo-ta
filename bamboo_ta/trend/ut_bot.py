"""UT Bot indicator (Series-first API)."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def ut_bot(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    source: pd.Series | None = None,
    key_value: float = 3.0,
    atr_length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """UT Bot Indicator."""
    atr_length = max(int(atr_length), 1)
    key_value = float(key_value)
    required = atr_length + 1

    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)

    if high is None or low is None or close is None:
        return None

    src = source if source is not None else close
    src = verify_series(src, required)
    if src is None:
        return None

    offset = get_offset(offset)

    prev_close = close.shift()
    true_range = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    atr = true_range.rolling(window=atr_length).mean()
    n_loss = key_value * atr

    trailing_stop = pd.Series(index=close.index, dtype=float)
    trailing_stop.iloc[0] = src.iloc[0]

    trailing_stop_values = trailing_stop.to_numpy(copy=True)
    src_values = src.to_numpy()
    n_loss_values = n_loss.to_numpy()
    for i in range(1, len(close)):
        prev_stop = trailing_stop_values[i - 1]
        curr_src = src_values[i]
        prev_src = src_values[i - 1]
        loss = n_loss_values[i]

        if curr_src > prev_stop and prev_src > prev_stop:
            trailing_stop_values[i] = max(prev_stop, curr_src - loss)
        elif curr_src < prev_stop and prev_src < prev_stop:
            trailing_stop_values[i] = min(prev_stop, curr_src + loss)
        elif curr_src > prev_stop:
            trailing_stop_values[i] = curr_src - loss
        else:
            trailing_stop_values[i] = curr_src + loss
    trailing_stop.iloc[:] = trailing_stop_values

    position = pd.Series(0, index=close.index, dtype=int)
    position_values = position.to_numpy(copy=True)
    for i in range(1, len(close)):
        prev_src = src_values[i - 1]
        curr_src = src_values[i]
        prev_stop = trailing_stop_values[i - 1]

        if prev_src < prev_stop and curr_src > prev_stop:
            position_values[i] = 1
        elif prev_src > prev_stop and curr_src < prev_stop:
            position_values[i] = -1
        else:
            position_values[i] = position_values[i - 1]
    position.iloc[:] = position_values

    buy_signal = (src > trailing_stop) & (src.shift(1) <= trailing_stop.shift(1))
    sell_signal = (src < trailing_stop) & (src.shift(1) >= trailing_stop.shift(1))

    result = pd.DataFrame(
        {
            "ut_bot_stop": trailing_stop,
            "ut_bot_position": position,
            "ut_bot_buy": buy_signal,
            "ut_bot_sell": sell_signal,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ut_bot.__doc__ = """
Name:
    UT Bot Indicator

Description:
    ATR-based trailing stop system popularized by HPotter. Emits the stop line, running
        position (+1 / -1), and buy/sell signal booleans.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.ut_bot. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = max(int(atr_length), 1)
    key_value = float(key_value)
    required = atr_length + 1
    prev_close = close.shift()
    true_range = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = true_range.rolling(window=atr_length).mean()
    n_loss = key_value * atr
    trailing_stop = pd.Series(index=close.index, dtype=float)

Availability:
    Leading missing rows on the default reference input: 0
    (ut_bot_stop, ut_bot_position, ut_bot_buy, ut_bot_sell).

Interpretation:
    Read ut_bot_stop alongside ut_bot_position on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - key_value (float): Used in key_value * atr. Default is 3.0.
    - atr_length (int): Window for average true range in bars. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ut_bot_stop``, ``ut_bot_position``, ``ut_bot_buy``, ``ut_bot_sell``.

Column meaning + practical usage:
    ut_bot_stop:
        Stop level in price units. Check which side of the position it applies to.
    ut_bot_position:
        Last direction after a stop crossing, +1 or -1. Zero precedes the first direction.
    ut_bot_buy:
        Calculation in local variables: (src > trailing_stop) & (src.shift(1) <=
        trailing_stop.shift(1))
    ut_bot_sell:
        Calculation in local variables: (src < trailing_stop) & (src.shift(1) >=
        trailing_stop.shift(1))

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ut_bot_stop', 'ut_bot_position', 'ut_bot_buy', 'ut_bot_sell']
    df[columns] = bta.ut_bot(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ut_bot(df['high'], df['low'], df['close'])
    df['custom_ut_bot_stop'] = result['ut_bot_stop']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ut_bot(df['high'], df['low'], df['close']).add_prefix('ut_bot_')
    df = df.join(result)

    # Practical usage: select rows where ut_bot_buy is active
    signals = df.loc[df['ut_bot_buy'].fillna(False)]

    # Method 4: Call through the pandas accessor
    result = df.bta.ut_bot()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ut_bot", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the ut_bot indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ut_bot indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ut_bot"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
