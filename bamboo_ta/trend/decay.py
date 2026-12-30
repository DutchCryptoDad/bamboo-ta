"""Bamboo TA calculations for decay."""

# -*- coding: utf-8 -*-
# decay.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def decay(
    close: pd.Series,
    length: int = 5,
    mode: str = "linear",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Decay."""
    length = int(length) if length > 0 else 5
    mode = (mode or "linear").lower()

    min_period = max(length, 1)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    close = close.copy()

    if mode in ("exponential", "exp"):
        diff = close.shift(1) - np.exp(-length)
        mode_suffix = "exp"
    else:
        diff = close.shift(1) - (1 / length)
        mode_suffix = "lin"

    if len(diff) > 0:
        first_close = close.iloc[0]
        diff.iloc[0] = first_close if not pd.isna(first_close) else np.nan

    zero_series = pd.Series(0, index=close.index)
    decay_values = pd.concat(
        [close.rename("close"), diff.rename("diff"), zero_series.rename("zero")],
        axis=1,
    ).max(axis=1)

    name = f"decay_{mode_suffix}"
    if prefix:
        name = f"{prefix}_{name}"
    decay_values.name = name

    fill_value = resolve_fillna(fillna)
    decay_values = apply_offset_and_fill(decay_values, offset=offset, fillna=fill_value)
    return decay_values


decay.__doc__ = """
Name:
    Decay

Description:
    Decay Indicator.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.decay. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    mode = (mode or 'linear').lower()
    min_period = max(length, 1)
    diff = close.shift(1) - np.exp(-length)
    diff = close.shift(1) - 1 / length
    diff.iloc[0] = first_close if not pd.isna(first_close) else np.nan
    zero_series = pd.Series(0, index=close.index)
    decay_values = pd.concat([close.rename('close'), diff.rename('diff'), zero_series.rename('zero')], axis=1).max(axis=1)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in decay_lin between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 5.
    - mode (str): Used in (mode or 'linear').lower(). Default is 'linear'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``decay_lin``.

Column meaning + practical usage:
    decay_lin:
        Track changes in decay_lin between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['decay_lin'] = bta.decay(df['close'])

    # Method 2: Named result and custom column
    result = bta.decay(df['close'])
    df['custom_decay'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.decay(df['close']).rename('decay_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.decay()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'decay_lin']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("decay", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the decay indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the decay indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["decay"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
