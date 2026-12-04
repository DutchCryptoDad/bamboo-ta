# -*- coding: utf-8 -*-
# pivot_point_supertrend.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def pivot_point_supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    prd: int = 2,
    factor: float = 3.0,
    atr_period: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Pivot Point SuperTrend."""
    prd = max(int(prd), 1)
    atr_period = max(int(atr_period), 1)
    factor = float(factor)
    offset = get_offset(offset)

    high = verify_series(high, prd + atr_period + 2)
    low = verify_series(low, prd + atr_period + 2)
    close = verify_series(close, prd + atr_period + 2)

    if high is None or low is None or close is None:
        return None

    df = pd.DataFrame({"high": high, "low": low, "close": close})
    n = len(df)
    high_vals = df["high"].to_numpy()
    low_vals = df["low"].to_numpy()

    pivot_highs = np.full(n, np.nan)
    pivot_lows = np.full(n, np.nan)

    for i in range(n):
        if i >= prd and i < n - prd:
            curr_high = high_vals[i]
            if all(high_vals[i - j] < curr_high for j in range(1, prd + 1)) and all(
                high_vals[i + j] < curr_high for j in range(1, prd + 1)
            ):
                idx = i + prd
                if idx < n:
                    pivot_highs[idx] = round(curr_high, 9)

            curr_low = low_vals[i]
            if all(low_vals[i - j] > curr_low for j in range(1, prd + 1)) and all(
                low_vals[i + j] > curr_low for j in range(1, prd + 1)
            ):
                idx = i + prd
                if idx < n:
                    pivot_lows[idx] = round(curr_low, 9)

    support = pd.Series(pivot_lows, index=df.index).ffill()
    resistance = pd.Series(pivot_highs, index=df.index).ffill()

    center = np.full(n, np.nan)
    for i in range(n):
        lastpp = (
            pivot_highs[i]
            if not np.isnan(pivot_highs[i])
            else pivot_lows[i]
            if not np.isnan(pivot_lows[i])
            else np.nan
        )
        if not np.isnan(lastpp):
            if i == 0 or np.isnan(center[i - 1]):
                center[i] = round(lastpp, 9)
            else:
                center[i] = round((center[i - 1] * 2 + lastpp) / 3, 9)
        else:
            if i > 0:
                center[i] = center[i - 1]

    center_series = pd.Series(center, index=df.index)

    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)

    atr = pd.Series(index=df.index, dtype="float64")
    alpha = atr_period
    for i in range(n):
        if i == 0:
            atr.iloc[i] = true_range.iloc[i]
        else:
            atr.iloc[i] = round(
                (true_range.iloc[i] + (alpha - 1) * atr.iloc[i - 1]) / alpha, 9
            )

    up = center_series - factor * atr
    dn = center_series + factor * atr

    tup = pd.Series(index=df.index, dtype="float64")
    tdown = pd.Series(index=df.index, dtype="float64")
    trend = pd.Series(index=df.index, dtype="float64")

    for i in range(n):
        if i == 0:
            tup.iloc[i] = up.iloc[i]
            tdown.iloc[i] = dn.iloc[i]
            trend.iloc[i] = 1
            continue

        prev_tup = tup.iloc[i - 1]
        prev_tdown = tdown.iloc[i - 1]

        if not pd.isna(prev_tup) and df["close"].iloc[i - 1] > prev_tup:
            tup.iloc[i] = max(up.iloc[i], prev_tup) if not pd.isna(up.iloc[i]) else prev_tup
        else:
            tup.iloc[i] = up.iloc[i]

        if not pd.isna(prev_tdown) and df["close"].iloc[i - 1] < prev_tdown:
            tdown.iloc[i] = min(dn.iloc[i], prev_tdown) if not pd.isna(dn.iloc[i]) else prev_tdown
        else:
            tdown.iloc[i] = dn.iloc[i]

        if not pd.isna(prev_tdown) and df["close"].iloc[i] > prev_tdown:
            trend.iloc[i] = 1
        elif not pd.isna(prev_tup) and df["close"].iloc[i] < prev_tup:
            trend.iloc[i] = -1
        else:
            trend.iloc[i] = trend.iloc[i - 1] if not pd.isna(trend.iloc[i - 1]) else 1

    supertrend = pd.Series(index=df.index, dtype="float64")
    for i in range(n):
        if trend.iloc[i] == 1:
            supertrend.iloc[i] = round(tup.iloc[i], 9)
        else:
            supertrend.iloc[i] = round(tdown.iloc[i], 9)

    trend_bool = trend == 1
    buy_signal = (trend == 1) & (trend.shift(1) == -1)
    sell_signal = (trend == -1) & (trend.shift(1) == 1)

    result = pd.DataFrame(
        {
            "supertrend": supertrend,
            "trend": trend,
            "buy_signal": buy_signal,
            "sell_signal": sell_signal,
            "center": center_series,
            "support": support,
            "resistance": resistance,
        }
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_cols: list[str] = []
    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=string_cols,
    )
    return result


pivot_point_supertrend.__doc__ = """
Name:
    Pivot Point SuperTrend

Description:
    Combines pivot-point derived levels with an ATR-based supertrend implementation.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - prd (int): Controls the prd calculation. Default is 2.
    - factor (float): Controls the factor calculation. Default is 3.0.
    - atr_period (int): Controls the atr period calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``supertrend``, ``trend``, ``buy_signal``, ``sell_signal``, ``center``, ``support``, ``resistance``.

Column meaning + practical usage:
    supertrend:
        Output component; interpret its level or state using the Description and Formula above.
    trend:
        Output component; interpret its level or state using the Description and Formula above.
    buy_signal:
        Output component; interpret its level or state using the Description and Formula above.
    sell_signal:
        Output component; interpret its level or state using the Description and Formula above.
    center:
        Output component; interpret its level or state using the Description and Formula above.
    support:
        Output component; interpret its level or state using the Description and Formula above.
    resistance:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['supertrend', 'trend', 'buy_signal', 'sell_signal', 'center', 'support', 'resistance']
    df[columns] = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close'])
    df['custom_supertrend'] = result['supertrend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pivot_point_supertrend(df['high'], df['low'], df['close']).add_prefix('pivot_point_supertrend_')
    df = df.join(result)

    # Practical usage: select rows where buy_signal is active
    signals = df.loc[df['buy_signal'].fillna(False)]

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the pivot_point_supertrend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['pivot_point_supertrend'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
