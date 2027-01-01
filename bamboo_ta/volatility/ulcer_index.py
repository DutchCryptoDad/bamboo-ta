"""Bamboo TA calculations for ulcer index."""

# -*- coding: utf-8 -*-
# ulcer_index.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def ulcer_index(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Ulcer Index."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    rolling_max = close.rolling(window=length).max()
    drawdown = 100 * (close - rolling_max) / rolling_max.replace(0, np.nan)
    drawdown_sq = drawdown.pow(2)
    ulcer = drawdown_sq.rolling(window=length).mean().pow(0.5)

    name = "ulcer_index"
    if prefix:
        name = f"{prefix}_{name}"
    ulcer.name = name

    fill_value = resolve_fillna(fillna)
    ulcer = apply_offset_and_fill(ulcer, offset=offset, fillna=fill_value)
    return ulcer


ulcer_index.__doc__ = """
Name:
    Ulcer Index

Description:
    The Ulcer Index is a volatility indicator that measures downside risk. Unlike
        standard deviation, which measures all volatility (both up and down), the
        Ulcer Index only considers drawdowns from recent highs. This makes it a
        better measure of investor pain because it focuses on losses.
        The indicator was created by Peter Martin and Byron McCann in 1987 and named
        for the stomach ulcers that investors might get from worrying about downside
        volatility in their investments.

        https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:ulcer_index

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.ulcer_index. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    rolling_max = close.rolling(window=length).max()
    drawdown = 100 * (close - rolling_max) / rolling_max.replace(0, np.nan)
    drawdown_sq = drawdown.pow(2)
    ulcer = drawdown_sq.rolling(window=length).mean().pow(0.5)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 26 leading missing rows.

Interpretation:
    Track changes in ulcer_index between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``ulcer_index``.

Column meaning + practical usage:
    ulcer_index:
        Track changes in ulcer_index between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['ulcer_index'] = bta.ulcer_index(df['close'])

    # Method 2: Named result and custom column
    result = bta.ulcer_index(df['close'])
    df['custom_ulcer_index'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.ulcer_index(df['close']).rename('ulcer_index_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.ulcer_index()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'ulcer_index']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ulcer_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://stockcharts.com/school/doku.php?id=chart_school:technical_indicators:ulcer_index
"""


def test():
    """
    Test function for the ulcer_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the ulcer_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["ulcer_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
