"""Bamboo TA calculations for mcginley dynamic."""

# -*- coding: utf-8 -*-
# mcginley_dynamic.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def mcginley_dynamic(
    close: pd.Series,
    length: int = 10,
    constant: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """McGinley Dynamic Indicator."""
    length = max(int(length), 1)
    constant = float(constant) if 0 < constant <= 1 else 1.0
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    values = close.values
    mcgd = np.zeros(len(values))
    mcgd[:] = np.nan
    mcgd[0] = values[0]

    for i in range(1, len(values)):
        denom = constant * length * (values[i] / mcgd[i - 1]) ** 4
        mcgd[i] = mcgd[i - 1] + ((values[i] - mcgd[i - 1]) / denom)

    mcgd_series = pd.Series(mcgd, index=close.index)
    name = "mcgd"
    if prefix:
        name = f"{prefix}_{name}"
    mcgd_series.name = name

    fill_value = resolve_fillna(fillna)
    mcgd_series = apply_offset_and_fill(mcgd_series, offset=offset, fillna=fill_value)
    return mcgd_series


mcginley_dynamic.__doc__ = """
Name:
    McGinley Dynamic Indicator

Description:
    Adaptive moving average that contracts/expands based on the ratio of price to the
        prior McGinley value, reducing lag and hugging price more closely than traditional
        moving averages.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.mcginley_dynamic. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    constant = float(constant) if 0 < constant <= 1 else 1.0
    denom = constant * length * (values[i] / mcgd[i - 1]) ** 4
    mcgd[i] = mcgd[i - 1] + (values[i] - mcgd[i - 1]) / denom
    mcgd_series = pd.Series(mcgd, index=close.index)
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in mcgd between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - constant (float): Used in 0 < constant <= 1. Default is 1.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``mcgd``.

Column meaning + practical usage:
    mcgd:
        Track changes in mcgd between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['mcgd'] = bta.mcginley_dynamic(df['close'])

    # Method 2: Named result and custom column
    result = bta.mcginley_dynamic(df['close'])
    df['custom_mcginley_dynamic'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.mcginley_dynamic(df['close']).rename('mcginley_dynamic_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.mcginley_dynamic()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'mcgd']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mcginley_dynamic", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the mcginley_dynamic indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["mcginley_dynamic"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
