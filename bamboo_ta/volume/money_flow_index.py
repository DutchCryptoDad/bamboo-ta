"""Bamboo TA calculations for money flow index."""

# -*- coding: utf-8 -*-
# money_flow_index.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def money_flow_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    window: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Money Flow Index (MFI)."""
    min_period = window + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, volume)):
        return None

    original_index = close.index
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    typical_price = (high + low + close) / 3.0
    up_down = np.where(
        typical_price > typical_price.shift(1),
        1,
        np.where(typical_price < typical_price.shift(1), -1, 0),
    )
    mfr = typical_price * volume * up_down

    min_periods = 0 if (isinstance(fillna, bool) and fillna) else window
    if min_periods == window:
        n_positive_mf = _rolling_reduce(
            mfr, window, lambda rows: np.where(rows >= 0, rows, 0.0).sum(axis=1)
        )
        n_negative_mf = _rolling_reduce(
            mfr, window, lambda rows: np.abs(np.where(rows < 0, rows, 0.0).sum(axis=1))
        )
    else:
        n_positive_mf = mfr.rolling(window, min_periods=min_periods).apply(
            lambda x: np.sum(np.where(x >= 0.0, x, 0.0)), raw=True
        )
        n_negative_mf = abs(
            mfr.rolling(window, min_periods=min_periods).apply(
                lambda x: np.sum(np.where(x < 0.0, x, 0.0)), raw=True
            )
        )

    mfi = n_positive_mf / n_negative_mf
    mfi = 100 - (100 / (1 + mfi))

    name = "mfi"
    if prefix:
        name = f"{prefix}_{name}"
    mfi.name = name
    mfi.index = original_index

    fill_value = resolve_fillna(fillna, numeric_default=50.0)
    mfi = apply_offset_and_fill(mfi, offset=offset, fillna=fill_value)
    return mfi


money_flow_index.__doc__ = """
Name:
    Money Flow Index (MFI)

Description:
    The Money Flow Index (MFI) uses both price and volume to measure buying and selling pressure.
        It is often referred to as volume-weighted RSI. MFI is a momentum indicator that analyzes
        the flow of money into and out of an asset. Values above 80 are considered overbought,
        while values below 20 are considered oversold.

        https://www.investopedia.com/terms/m/mfi.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volume.money_flow_index. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = window + 1
    high = high.reset_index(drop=True)
    low = low.reset_index(drop=True)
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    typical_price = (high + low + close) / 3.0
    up_down = np.where(typical_price > typical_price.shift(1), 1, np.where(typical_price < typical_price.shift(1), -1, 0))
    mfr = typical_price * volume * up_down

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in mfi between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Number of observations in the window. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mfi``.

Column meaning + practical usage:
    mfi:
        Track changes in mfi between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mfi'] = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume'])
    df['custom_money_flow_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.money_flow_index(df['high'], df['low'], df['close'], df['volume']).rename('money_flow_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mfi']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.money_flow_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("money_flow_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/m/mfi.asp
"""


def test():
    """
    Test function for the money_flow_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the money_flow_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["money_flow_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
