"""Bamboo TA calculations for waddah attar explosion."""

# -*- coding: utf-8 -*-
# waddah_attar_explosion.py (refactored)

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def waddah_attar_explosion(
    close: pd.Series,
    sensitivity: int = 150,
    fast_length: int = 20,
    slow_length: int = 40,
    channel_length: int = 20,
    dead_zone: int = 20,
    mult: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Waddah Attar Explosion."""
    min_period = max(channel_length, slow_length) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    macd_fast = close.ewm(span=fast_length, adjust=False).mean()
    macd_slow = close.ewm(span=slow_length, adjust=False).mean()
    macd_diff = macd_fast - macd_slow
    t1 = (macd_diff - macd_diff.shift(1)) * sensitivity

    middle_band = close.rolling(window=channel_length).mean()
    std_dev = close.rolling(window=channel_length).std(ddof=0)
    upper_band = middle_band + (std_dev * mult)
    lower_band = middle_band - (std_dev * mult)
    explosion_line = upper_band - lower_band

    trend_up = pd.Series(np.where(t1 >= 0, t1, 0), index=close.index)
    trend_down = pd.Series(np.where(t1 < 0, -t1, 0), index=close.index)
    dead_zone_line = pd.Series(dead_zone, index=close.index, dtype=float)

    columns = {
        "trend_up": trend_up,
        "trend_down": trend_down,
        "explosion_line": explosion_line,
        "dead_zone_line": dead_zone_line,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


waddah_attar_explosion.__doc__ = """
Name:
    Waddah Attar Explosion

Description:
    Waddah Attar Explosion

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.waddah_attar_explosion. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(channel_length, slow_length) + 1
    macd_fast = close.ewm(span=fast_length, adjust=False).mean()
    macd_slow = close.ewm(span=slow_length, adjust=False).mean()
    macd_diff = macd_fast - macd_slow
    t1 = (macd_diff - macd_diff.shift(1)) * sensitivity
    middle_band = close.rolling(window=channel_length).mean()
    std_dev = close.rolling(window=channel_length).std(ddof=0)
    upper_band = middle_band + std_dev * mult

Availability:
    Leading missing rows on the default reference input: 0
    (trend_up, trend_down, dead_zone_line); 19 (explosion_line).

Interpretation:
    Read trend_up alongside trend_down on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - sensitivity (int): Used in (macd_diff - macd_diff.shift(1)) * sensitivity. Default is 150.
    - fast_length (int): FAST window in bars. Default is 20.
    - slow_length (int): SLOW window in bars. Default is 40.
    - channel_length (int): CHANNEL window in bars. Default is 20.
    - dead_zone (int): Used in pd.Series(dead_zone, index=close.index, dtype=float). Default is 20.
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
        Calculation in local variables: upper_band - lower_band
    dead_zone_line:
        Calculation in local variables: pd.Series(dead_zone, index=close.index, dtype=float)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['trend_up', 'trend_down', 'explosion_line', 'dead_zone_line']
    df[columns] = bta.waddah_attar_explosion(df['close'])

    # Method 2: Named result and individual column access
    result = bta.waddah_attar_explosion(df['close'])
    df['custom_trend_up'] = result['trend_up']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.waddah_attar_explosion(df['close']).add_prefix('waddah_attar_explosion_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.waddah_attar_explosion()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'trend_up']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("waddah_attar_explosion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the waddah_attar_explosion indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["waddah_attar_explosion"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
