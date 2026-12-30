"""TTM Trend indicator (Series-first API)."""

import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def ttm_trend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    length: int = 6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """TTM Trend."""
    length = max(int(length), 1)
    high = verify_series(high, length)
    low = verify_series(low, length)
    close = verify_series(close, length)

    if high is None or low is None or close is None:
        return None

    offset = get_offset(offset)

    hl2 = (high + low) / 2
    trend_avg = hl2.copy()
    for i in range(1, length):
        trend_avg = trend_avg + hl2.shift(i)
    trend_avg = trend_avg / length

    trend_values = (close > trend_avg).astype(int).replace(0, -1)

    result = pd.DataFrame({"ttm_trend": trend_values}, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


ttm_trend.__doc__ = """
Name:
    TTM Trend

Description:
    Compares the closing price to the average HL2 of the previous `length` bars and
        outputs +1/-1 trend states.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.ttm_trend. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    hl2 = (high + low) / 2
    trend_avg = trend_avg + hl2.shift(i)
    trend_avg = trend_avg / length

Availability:
    Leading missing rows on the default reference input: 0
    (ttm_trend).

Interpretation:
    Use ttm_trend as the TTM Trend output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 6.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ttm_trend``.

Column meaning + practical usage:
    ttm_trend:
        Use ttm_trend as the TTM Trend output. Compare consecutive valid observations on the
        original candle index.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ttm_trend']
    df[columns] = bta.ttm_trend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.ttm_trend(df['high'], df['low'], df['close'])
    df['custom_ttm_trend'] = result['ttm_trend']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.ttm_trend(df['high'], df['low'], df['close']).add_prefix('ttm_trend_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'ttm_trend']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.ttm_trend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ttm_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the ttm_trend indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ttm_trend indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ttm_trend"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
