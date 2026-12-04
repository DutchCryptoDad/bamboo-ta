# -*- coding: utf-8 -*-
# range_filter.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def range_filter(
    close: pd.Series,
    period: int = 100,
    multiplier: float = 3.0,
    backfill: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Range Filter Buy and Sell Indicator."""
    period = max(int(period), 1)
    close = verify_series(close, period + 1)
    offset = get_offset(offset)

    if close is None:
        return None

    def ema(series: pd.Series, span: int) -> pd.Series:
        return series.ewm(span=span, adjust=False).mean()

    price = close
    abs_diff = (price - price.shift(1)).abs()
    avg_range = ema(abs_diff, period)
    smooth_range = ema(avg_range, period * 2 - 1) * multiplier

    filt = price.copy()
    for i in range(1, len(price)):
        prev_filt = filt.iloc[i - 1]
        if price.iloc[i] > prev_filt:
            filt.iloc[i] = max(prev_filt, price.iloc[i] - smooth_range.iloc[i])
        elif price.iloc[i] < prev_filt:
            filt.iloc[i] = min(prev_filt, price.iloc[i] + smooth_range.iloc[i])
        else:
            filt.iloc[i] = prev_filt

    upward = np.zeros(len(price))
    downward = np.zeros(len(price))

    for i in range(1, len(price)):
        if filt.iloc[i] > filt.iloc[i - 1]:
            upward[i] = upward[i - 1] + 1
            downward[i] = 0
        elif filt.iloc[i] < filt.iloc[i - 1]:
            downward[i] = downward[i - 1] + 1
            upward[i] = 0
        else:
            upward[i] = upward[i - 1]
            downward[i] = downward[i - 1]

    high_band = filt + smooth_range
    low_band = filt - smooth_range

    long_signal = (
        ((price > filt) & (price > price.shift(1)) & (upward > 0))
        | ((price > filt) & (price < price.shift(1)) & (upward > 0))
    )
    short_signal = (
        ((price < filt) & (price < price.shift(1)) & (downward > 0))
        | ((price < filt) & (price > price.shift(1)) & (downward > 0))
    )

    cond_ini = np.zeros(len(price))
    for i in range(1, len(price)):
        if long_signal.iloc[i]:
            cond_ini[i] = 1
        elif short_signal.iloc[i]:
            cond_ini[i] = -1
        else:
            cond_ini[i] = cond_ini[i - 1]

    cond_series = pd.Series(cond_ini, index=price.index)
    long_signal = long_signal & (cond_series.shift(1) == -1)
    short_signal = short_signal & (cond_series.shift(1) == 1)

    result = pd.DataFrame(
        {
            "range_filter": filt,
            "high_band": high_band,
            "low_band": low_band,
            "long_signal": long_signal.astype(int),
            "short_signal": short_signal.astype(int),
        },
        index=price.index,
    )

    if backfill:
        result[["range_filter", "high_band", "low_band"]] = result[
            ["range_filter", "high_band", "low_band"]
        ].bfill()

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


range_filter.__doc__ = """
Name:
    Range Filter Buy and Sell Indicator

Description:
    Volatility-adjusted filter with bands and breakout signals. Supports optional backfill
        of the band/filter series plus standard offset/fill behavior.

Parameters:
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 100.
    - multiplier (float): Controls the multiplier calculation. Default is 3.0.
    - backfill (bool): Controls the backfill calculation. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``range_filter``, ``high_band``, ``low_band``, ``long_signal``, ``short_signal``.

Column meaning + practical usage:
    range_filter:
        Output component; interpret its level or state using the Description and Formula above.
    high_band:
        Output component; interpret its level or state using the Description and Formula above.
    low_band:
        Output component; interpret its level or state using the Description and Formula above.
    long_signal:
        Output component; interpret its level or state using the Description and Formula above.
    short_signal:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['range_filter', 'high_band', 'low_band', 'long_signal', 'short_signal']
    df[columns] = bta.range_filter(df['close'])

    # Method 2: Named result and individual column access
    result = bta.range_filter(df['close'])
    df['custom_range_filter'] = result['range_filter']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.range_filter(df['close']).add_prefix('range_filter_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.range_filter()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'range_filter']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the range_filter indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['range_filter'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
