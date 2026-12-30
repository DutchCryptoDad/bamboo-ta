"""Bamboo TA calculations for cumulative return."""

# -*- coding: utf-8 -*-
# cumulative_return.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def cumulative_return(
    close: pd.Series,
    scalar: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Cumulative Return."""
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if close is None or close.empty:
        return None

    base = close.iloc[0]
    if base == 0:
        result = close.copy() * 0.0
    else:
        result = (close / base) - 1
        result = result * scalar

    name = "cumulative_return"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=-1.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


cumulative_return.__doc__ = """
Name:
    Cumulative Return

Description:
    Measures total return relative to the first observation. Expressed as
        ``(close / close_0 - 1) * scalar`` so the result reflects percentage gain
        when scalar=100.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.cumulative_return. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    fill_value = resolve_fillna(fillna, numeric_default=-1.0)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in cumulative_return between valid observations. Preserve missing values
    when comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - scalar (float): Scale factor applied to the calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``cumulative_return``.

Column meaning + practical usage:
    cumulative_return:
        Track changes in cumulative_return between valid observations. Preserve missing values
        when comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['cumulative_return'] = bta.cumulative_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.cumulative_return(df['close'])
    df['custom_cumulative_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.cumulative_return(df['close']).rename('cumulative_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.cumulative_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'cumulative_return']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cumulative_return", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for cumulative_return."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["cumulative_return"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
