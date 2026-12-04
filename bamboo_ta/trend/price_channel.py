# -*- coding: utf-8 -*-
# price_channel.py
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    resolve_fillna,
    verify_series,
)


def price_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Price Channel (PPC)."""
    period = max(int(period), 1)
    offset = get_offset(offset)

    high = verify_series(high, period)
    low = verify_series(low, period)
    close = verify_series(close, period)

    if high is None or low is None or close is None:
        return None

    highest_high = high.rolling(window=period, min_periods=1).max()
    lowest_low = low.rolling(window=period, min_periods=1).min()
    mid = (highest_high + lowest_low) / 2
    percent_p = (close - lowest_low) / (highest_high - lowest_low) * 100
    percent_p = percent_p.replace([pd.NA, pd.NaT, float("inf"), float("-inf")], pd.NA)

    data = {
        "ppc_upper": highest_high,
        "ppc_mid": mid,
        "ppc_lower": lowest_low,
        "percent_p": percent_p,
    }
    result = pd.DataFrame(data, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


price_channel.__doc__ = """
Name:
    Price Channel (PPC)

Description:
    Highest-high / lowest-low channel with midpoint and percent position.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ppc_upper``, ``ppc_mid``, ``ppc_lower``, ``percent_p``.

Column meaning + practical usage:
    ppc_upper:
        Output component; interpret its level or state using the Description and Formula above.
    ppc_mid:
        Output component; interpret its level or state using the Description and Formula above.
    ppc_lower:
        Output component; interpret its level or state using the Description and Formula above.
    percent_p:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ppc_upper', 'ppc_mid', 'ppc_lower', 'percent_p']
    df[columns] = bta.price_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.price_channel(df['high'], df['low'], df['close'])
    df['custom_ppc_upper'] = result['ppc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.price_channel(df['high'], df['low'], df['close']).add_prefix('price_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ppc_upper', 'ppc_lower']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the price_channel indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['price_channel'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
