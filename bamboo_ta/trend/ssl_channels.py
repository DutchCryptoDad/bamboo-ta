"""SSL Channels indicator (Series-first API)."""
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def ssl_channels(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    source: pd.Series | None = None,
    length: int = 10,
    mamode: str = "sma",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """SSL Channels."""
    length = int(length)
    if length <= 0:
        raise ValueError("length must be a positive integer")
    if mamode.lower() != "sma":
        raise ValueError(f"mamode '{mamode}' not supported (only 'sma')")

    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)

    if high is None or low is None or close is None:
        return None

    price = source if source is not None else close
    price = verify_series(price, length)
    offset = get_offset(offset)

    sma_high = high.rolling(window=length).mean()
    sma_low = low.rolling(window=length).mean()

    hlv = pd.Series(
        np.where(
            price > sma_high,
            1,
            np.where(price < sma_low, -1, np.nan),
        ),
        index=close.index,
    ).ffill()

    ssl_down = sma_high.where(hlv < 0, sma_low)
    ssl_up = sma_low.where(hlv < 0, sma_high)

    result = pd.DataFrame(
        {
            "ssl_down": ssl_down,
            "ssl_up": ssl_up,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ssl_channels.__doc__ = """
Name:
    SSL Channels

Description:
    Basic SSL channel built from high/low SMAs. Price crossing above/below the
        envelopes flips the channel direction to highlight trend shifts.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - length (int): Primary lookback length. Default is 10.
    - mamode (str): Controls the mamode calculation. Default is 'sma'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ssl_down``, ``ssl_up``.

Column meaning + practical usage:
    ssl_down:
        Output component; interpret its level or state using the Description and Formula above.
    ssl_up:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ssl_down', 'ssl_up']
    df[columns] = bta.ssl_channels(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ssl_channels(df['high'], df['low'], df['close'])
    df['custom_ssl_down'] = result['ssl_down']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ssl_channels(df['high'], df['low'], df['close']).add_prefix('ssl_channels_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ssl_down']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the ssl_channels indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['ssl_channels'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
