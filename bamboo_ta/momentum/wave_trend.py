# -*- coding: utf-8 -*-
# wave_trend.py (refactored)

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def wave_trend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    chlen: int = 10,
    avg: int = 21,
    smalen: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Wave Trend."""
    min_period = max(chlen, avg, smalen) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    hlc3 = (high + low + close) / 3
    esa = hlc3.ewm(span=chlen, adjust=False).mean()
    abs_diff = (hlc3 - esa).abs()
    d = abs_diff.ewm(span=chlen, adjust=False).mean()
    ci = (hlc3 - esa) / (0.015 * d)
    tci = ci.ewm(span=avg, adjust=False).mean()
    wt1 = tci
    wt2 = wt1.rolling(window=smalen).mean()

    columns = {
        "wt1": wt1,
        "wt2": wt2,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


wave_trend.__doc__ = """
Name:
    Wave Trend

Description:
    WaveTrend

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - chlen (int): Controls the chlen calculation. Default is 10.
    - avg (int): Controls the avg calculation. Default is 21.
    - smalen (int): Controls the smalen calculation. Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``wt1``, ``wt2``.

Column meaning + practical usage:
    wt1:
        Output component; interpret its level or state using the Description and Formula above.
    wt2:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['wt1', 'wt2']
    df[columns] = bta.wave_trend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.wave_trend(df['high'], df['low'], df['close'])
    df['custom_wt1'] = result['wt1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.wave_trend(df['high'], df['low'], df['close']).add_prefix('wave_trend_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'wt1']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the wave_trend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['wave_trend'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
