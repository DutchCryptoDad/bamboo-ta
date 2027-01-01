"""Bamboo TA calculations for quantile."""

# -*- coding: utf-8 -*-
# quantile.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def quantile(
    close: pd.Series,
    length: int = 30,
    q: float = 0.5,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Quantile."""
    if not 0 < q < 1:
        raise ValueError("q must be between 0 and 1")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    length = int(length) if length and length > 0 else 30
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    result = close.rolling(window=length, min_periods=min_periods).quantile(q)

    q_str = str(q).replace(".", "_")
    name = f"quantile_{q_str}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


quantile.__doc__ = """
Name:
    Quantile

Description:
    Calculates the rolling q-th quantile of a series (e.g., 0.5 for median).

Sources:
    Bamboo TA implementation in bamboo_ta.utility.quantile. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    q_str = str(q).replace('.', '_')
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 29 leading missing rows.

Interpretation:
    Track changes in quantile_0_5 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - q (float): Used in 0 < q < 1. Default is 0.5.
    - min_periods (int | None): Minimum observations required for a valid window. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``quantile_0_5``.

Column meaning + practical usage:
    quantile_0_5:
        Track changes in quantile_0_5 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['quantile_0_5'] = bta.quantile(df['close'])

    # Method 2: Named result and custom column
    result = bta.quantile(df['close'])
    df['custom_quantile'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.quantile(df['close']).rename('quantile_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.quantile()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'quantile_0_5']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("quantile", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the quantile indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["quantile"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
