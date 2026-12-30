"""Bamboo TA calculations for st dev."""

# -*- coding: utf-8 -*-
# st_dev.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_stdev,
    apply_offset_and_fill,
    resolve_fillna,
)


def st_dev(
    series: pd.Series,
    period: int,
    ddof: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Standard Deviation."""
    if period <= 0:
        raise ValueError("period must be a positive integer")

    if ddof < 0 or ddof >= period:
        raise ValueError(f"ddof must be between 0 and {period - 1}")

    series = verify_series(series, period)
    offset = get_offset(offset)

    if series is None:
        return None

    result = calculate_stdev(series, window=period, ddof=ddof)

    name = series.name or "st_dev"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


st_dev.__doc__ = """
Name:
    Standard Deviation

Description:
    Computes the rolling standard deviation, a measure of dispersion/volatility.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.st_dev. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 19 leading missing rows.

Interpretation:
    Track changes in close between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - series (pandas.Series): Input values.
    - period (int): Primary lookback period.
    - ddof (int): Degrees of freedom subtracted from the sample size in the divisor. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``close``.

Column meaning + practical usage:
    close:
        Closing value for the output candle.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['close'] = bta.st_dev(df['close'], 5)

    # Method 2: Named result and custom column
    result = bta.st_dev(df['close'], 5)
    df['custom_st_dev'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.st_dev(df['close'], 5).rename('st_dev_joined')
    df = df.join(joined)

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'close']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.st_dev(series=df['close'], period=5)

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("st_dev", alias="feature", series=df['close'], period=5)
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the st_dev indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["st_dev"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
