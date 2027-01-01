"""Bamboo TA calculations for percent price channel."""

# -*- coding: utf-8 -*-
# percent_price_channel.py
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def percent_price_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 20,
    mult: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Percent Change Channel (PCC)."""
    period = max(int(period), 1)
    mult = float(mult)
    offset = get_offset(offset)

    high = verify_series(high, period + 1)
    low = verify_series(low, period + 1)
    close = verify_series(close, period + 1)

    if high is None or low is None or close is None:
        return None

    prev_close = close.shift()
    close_change = ((close - prev_close) / prev_close) * 100
    high_change = ((high - close) / close) * 100
    low_change = ((low - close) / close) * 100
    delta = high_change - low_change

    ema1_mid = close_change.ewm(span=period, adjust=False).mean()
    ema2_mid = ema1_mid.ewm(span=period, adjust=False).mean()
    mid = 2 * ema1_mid - ema2_mid

    ema1_range = delta.ewm(span=period, adjust=False).mean()
    ema2_range = ema1_range.ewm(span=period, adjust=False).mean()
    rangema = 2 * ema1_range - ema2_range

    pcc_upper = mid + rangema * mult
    pcc_lower = mid - rangema * mult

    data = {
        "pcc_upper": pcc_upper,
        "pcc_rangema": rangema,
        "pcc_lower": pcc_lower,
    }
    result = pd.DataFrame(data, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


percent_price_channel.__doc__ = """
Name:
    Percent Change Channel (PCC)

Description:
    Percent-based Keltner-like channel built from zero-lag EMAs of percent changes.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.percent_price_channel. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    mult = float(mult)
    prev_close = close.shift()
    close_change = (close - prev_close) / prev_close * 100
    high_change = (high - close) / close * 100
    low_change = (low - close) / close * 100
    delta = high_change - low_change
    ema1_mid = close_change.ewm(span=period, adjust=False).mean()
    ema2_mid = ema1_mid.ewm(span=period, adjust=False).mean()

Availability:
    Leading missing rows on the default reference input: 1
    (pcc_upper, pcc_lower); 0 (pcc_rangema).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - period (int): Primary lookback period. Default is 20.
    - mult (float): Multiplier for the calculated distance. Default is 2.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pcc_upper``, ``pcc_rangema``, ``pcc_lower``.

Column meaning + practical usage:
    pcc_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    pcc_rangema:
        Calculation in local variables: 2 * ema1_range - ema2_range
    pcc_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['pcc_upper', 'pcc_rangema', 'pcc_lower']
    df[columns] = bta.percent_price_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.percent_price_channel(df['high'], df['low'], df['close'])
    df['custom_pcc_upper'] = result['pcc_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percent_price_channel(df['high'], df['low'], df['close']).add_prefix('percent_price_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'pcc_upper', 'pcc_lower']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.percent_price_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percent_price_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the percent_price_channel indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["percent_price_channel"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
