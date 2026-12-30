"""Bamboo TA calculations for force index."""

# -*- coding: utf-8 -*-
# force_index.py (refactored)
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def force_index(
    close: pd.Series,
    volume: pd.Series,
    window: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Force Index (FI)."""
    min_period = window + 1
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    original_index = close.index
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)

    fi = (close - close.shift(1)) * volume
    fi_ema = fi.ewm(span=window, adjust=False).mean()

    name = "fi"
    if prefix:
        name = f"{prefix}_{name}"
    fi_ema.name = name
    fi_ema.index = original_index

    fill_value = resolve_fillna(fillna)
    fi_ema = apply_offset_and_fill(fi_ema, offset=offset, fillna=fill_value)
    return fi_ema


force_index.__doc__ = """
Name:
    Force Index (FI)

Description:
    The Force Index (FI) illustrates how strong the actual buying or selling pressure is.
        It combines price movement and volume to quantify the force behind a price move.
        A rising FI indicates increasing buying pressure, while a falling FI suggests
        increasing selling pressure.

        https://www.investopedia.com/terms/f/force-index.asp

Sources:
    Bamboo TA implementation in bamboo_ta.volume.force_index. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = window + 1
    close = close.reset_index(drop=True)
    volume = volume.reset_index(drop=True)
    fi = (close - close.shift(1)) * volume
    fi_ema = fi.ewm(span=window, adjust=False).mean()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in fi between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - window (int): Number of observations in the window. Default is 13.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``fi``.

Column meaning + practical usage:
    fi:
        Track changes in fi between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['fi'] = bta.force_index(df['close'], df['volume'])

    # Method 2: Named result and custom column
    result = bta.force_index(df['close'], df['volume'])
    df['custom_force_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.force_index(df['close'], df['volume']).rename('force_index_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'fi']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.force_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("force_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/f/force-index.asp
"""


def test():
    """
    Test function for the force_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the force_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["force_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
