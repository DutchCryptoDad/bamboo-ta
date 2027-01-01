"""Bamboo TA calculations for waddah attar explosion atr."""

# -*- coding: utf-8 -*-
# waddah_attar_explosion_atr.py (refactored)

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def waddah_attar_explosion_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    sensitivity: int = 150,
    fast_length: int = 20,
    slow_length: int = 40,
    channel_length: int = 20,
    mult: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Waddah Attar Explosion Atr."""
    min_period = max(channel_length, slow_length, 100) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    def calculate_rma(series: pd.Series, period: int) -> pd.Series:
        return series.ewm(alpha=1 / period, adjust=False).mean()

    true_range = pd.concat(
        [
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ],
        axis=1,
    ).max(axis=1)
    dead_zone = calculate_rma(true_range, 100) * 3.7

    macd_fast = close.ewm(span=fast_length, adjust=False).mean()
    macd_slow = close.ewm(span=slow_length, adjust=False).mean()
    macd_diff = macd_fast - macd_slow
    t1 = (macd_diff - macd_diff.shift(1)) * sensitivity

    bb_middle = close.rolling(window=channel_length).mean()
    bb_std = close.rolling(window=channel_length).std()
    bb_upper = bb_middle + (bb_std * mult)
    bb_lower = bb_middle - (bb_std * mult)
    explosion_line = bb_upper - bb_lower

    trend_up = pd.Series(np.where(t1 >= 0, t1, 0), index=close.index)
    trend_down = pd.Series(np.where(t1 < 0, -t1, 0), index=close.index)

    columns = {
        "trend_up": trend_up,
        "trend_down": trend_down,
        "explosion_line": explosion_line,
        "dead_zone_line": dead_zone,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


waddah_attar_explosion_atr.__doc__ = """
Name:
    Waddah Attar Explosion ATR

Description:
    Waddah Attar Explosion ATR

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.waddah_attar_explosion_atr. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(channel_length, slow_length, 100) + 1
    true_range = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    dead_zone = calculate_rma(true_range, 100) * 3.7
    macd_fast = close.ewm(span=fast_length, adjust=False).mean()
    macd_slow = close.ewm(span=slow_length, adjust=False).mean()
    macd_diff = macd_fast - macd_slow
    t1 = (macd_diff - macd_diff.shift(1)) * sensitivity
    bb_middle = close.rolling(window=channel_length).mean()

Availability:
    Leading missing rows on the default reference input: 0
    (trend_up, trend_down, dead_zone_line); 19 (explosion_line).

Interpretation:
    Read trend_up alongside trend_down on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - sensitivity (int): Used in (macd_diff - macd_diff.shift(1)) * sensitivity. Default is 150.
    - fast_length (int): FAST window in bars. Default is 20.
    - slow_length (int): SLOW window in bars. Default is 40.
    - channel_length (int): CHANNEL window in bars. Default is 20.
    - mult (float): Multiplier for the calculated distance. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``trend_up``, ``trend_down``, ``explosion_line``, ``dead_zone_line``.

Column meaning + practical usage:
    trend_up:
        Calculation in local variables: pd.Series(np.where(t1 >= 0, t1, 0), index=close.index)
    trend_down:
        Calculation in local variables: pd.Series(np.where(t1 < 0, -t1, 0), index=close.index)
    explosion_line:
        Calculation in local variables: bb_upper - bb_lower
    dead_zone_line:
        Calculation in local variables: calculate_rma(true_range, 100) * 3.7

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend_up', 'trend_down', 'explosion_line', 'dead_zone_line']
    df[columns] = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close'])
    df['custom_trend_up'] = result['trend_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.waddah_attar_explosion_atr(df['high'], df['low'], df['close']).add_prefix('waddah_attar_explosion_atr_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend_up']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.waddah_attar_explosion_atr()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("waddah_attar_explosion_atr", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the waddah_attar_explosion_atr indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["waddah_attar_explosion_atr"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
