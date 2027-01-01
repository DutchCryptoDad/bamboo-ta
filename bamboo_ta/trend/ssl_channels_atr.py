"""SSL Channels ATR indicator (Series-first API)."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def ssl_channels_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    source: pd.Series | None = None,
    length: int = 21,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """SSL Channels ATR."""
    length = int(length)
    atr_length = int(atr_length)
    if length <= 0 or atr_length <= 0:
        raise ValueError("length and atr_length must be positive integers")

    required = max(length, atr_length) + 1
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)

    if high is None or low is None or close is None:
        return None

    price = source if source is not None else close
    price = verify_series(price, required)
    offset = get_offset(offset)

    prev_close = close.shift()
    true_range = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    atr = true_range.rolling(window=atr_length, min_periods=1).mean()

    sma_high = high.rolling(window=length).mean() + atr
    sma_low = low.rolling(window=length).mean() - atr

    hlv = pd.Series(
        np.where(
            price > sma_high,
            1,
            np.where(price < sma_low, -1, np.nan),
        ),
        index=close.index,
    ).ffill()

    ssl_atr_down = sma_high.where(hlv < 0, sma_low)
    ssl_atr_up = sma_low.where(hlv < 0, sma_high)

    result = pd.DataFrame(
        {
            "ssl_atr_down": ssl_atr_down,
            "ssl_atr_up": ssl_atr_up,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ssl_channels_atr.__doc__ = """
Name:
    SSL Channels ATR

Description:
    SSL channels with ATR padding around the moving-average envelopes. The ATR expands
        the high/low SMAs so that the channel adapts to current volatility while retaining
        the original SSL switching rules.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.ssl_channels_atr. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    atr_length = int(atr_length)
    required = max(length, atr_length) + 1
    prev_close = close.shift()
    true_range = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = true_range.rolling(window=atr_length, min_periods=1).mean()
    sma_high = high.rolling(window=length).mean() + atr
    sma_low = low.rolling(window=length).mean() - atr
    hlv = pd.Series(np.where(price > sma_high, 1, np.where(price < sma_low, -1, np.nan)), index=close.index).ffill()

Availability:
    Leading missing rows on the default reference input: 20
    (ssl_atr_down, ssl_atr_up).

Interpretation:
    Read ssl_atr_down alongside ssl_atr_up on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - source (pandas.Series | None): Input source or source selector. Default is None.
    - length (int): Primary lookback length. Default is 21.
    - atr_length (int): Window for average true range in bars. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ssl_atr_down``, ``ssl_atr_up``.

Column meaning + practical usage:
    ssl_atr_down:
        Calculation in local variables: sma_high.where(hlv < 0, sma_low)
    ssl_atr_up:
        Calculation in local variables: sma_low.where(hlv < 0, sma_high)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ssl_atr_down', 'ssl_atr_up']
    df[columns] = bta.ssl_channels_atr(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ssl_channels_atr(df['high'], df['low'], df['close'])
    df['custom_ssl_atr_down'] = result['ssl_atr_down']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ssl_channels_atr(df['high'], df['low'], df['close']).add_prefix('ssl_channels_atr_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ssl_atr_down']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.ssl_channels_atr()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ssl_channels_atr", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the ssl_channels_atr indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["ssl_channels_atr"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
