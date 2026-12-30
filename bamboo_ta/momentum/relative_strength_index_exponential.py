"""Bamboo TA calculations for relative strength index exponential."""

# -*- coding: utf-8 -*-
# relative_strength_index_exponential.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def relative_strength_index_exponential(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Relative Strength Index Exponential (RSX)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    values = close.to_numpy(float)
    n = len(values)
    rsx = np.full(n, np.nan, dtype=float)

    if n < length:
        return pd.Series(rsx, index=close.index, name="rsx")

    vC = v1C = 0.0
    v4 = v8 = v10 = v14 = v18 = v20 = 0.0
    f0 = f8 = f10 = f18 = f20 = f28 = f30 = f38 = f40 = f48 = f50 = f58 = f60 = f68 = f70 = f78 = (
        f80
    ) = f88 = f90 = 0.0

    rsx[length - 1] = 0.0

    for i in range(length, n):
        if f90 == 0.0:
            f90 = 1.0
            f0 = 0.0
            f88 = max(length - 1.0, 5.0)
            f8 = 100.0 * values[i]
            f18 = 3.0 / (length + 2.0)
            f20 = 1.0 - f18
        else:
            if f88 <= f90:
                f90 = f88 + 1.0
            else:
                f90 = f90 + 1.0

            f10 = f8
            f8 = 100.0 * values[i]
            v8 = f8 - f10
            f28 = f20 * f28 + f18 * v8
            f30 = f18 * f28 + f20 * f30
            vC = 1.5 * f28 - 0.5 * f30
            f38 = f20 * f38 + f18 * vC
            f40 = f18 * f38 + f20 * f40
            v10 = 1.5 * f38 - 0.5 * f40
            f48 = f20 * f48 + f18 * v10
            f50 = f18 * f48 + f20 * f50
            v14 = 1.5 * f48 - 0.5 * f50
            f58 = f20 * f58 + f18 * abs(v8)
            f60 = f18 * f58 + f20 * f60
            v18 = 1.5 * f58 - 0.5 * f60
            f68 = f20 * f68 + f18 * v18
            f70 = f18 * f68 + f20 * f70
            v1C = 1.5 * f68 - 0.5 * f70
            f78 = f20 * f78 + f18 * v1C
            f80 = f18 * f78 + f20 * f80
            v20 = 1.5 * f78 - 0.5 * f80

            if f88 >= f90 and f8 != f10:
                f0 = 1.0
            if f88 == f90 and f0 == 0.0:
                f90 = 0.0

        if f88 < f90 and v20 > 1e-10:
            v4 = (v14 / v20 + 1.0) * 50.0
            v4 = min(max(v4, 0.0), 100.0)
        else:
            v4 = 50.0

        rsx[i] = v4

    series = pd.Series(rsx, index=close.index)
    name = "rsx"
    if prefix:
        name = f"{prefix}_{name}"
    series.name = name

    fill_value = resolve_fillna(fillna)
    series = apply_offset_and_fill(series, offset=offset, fillna=fill_value)
    return series


relative_strength_index_exponential.__doc__ = """
Name:
    Relative Strength Index Exponential (RSX)

Description:
    Jurik-style smoothed RSI implementation (aka RSX) that reduces noise
        while preserving responsiveness.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.relative_strength_index_exponential. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    f88 = max(length - 1.0, 5.0)
    f8 = 100.0 * values[i]
    f18 = 3.0 / (length + 2.0)
    f20 = 1.0 - f18
    f90 = f88 + 1.0
    f90 = f90 + 1.0
    f8 = 100.0 * values[i]
    v8 = f8 - f10

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in rsx between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``rsx``.

Column meaning + practical usage:
    rsx:
        Track changes in rsx between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['rsx'] = bta.relative_strength_index_exponential(df['close'])

    # Method 2: Named result and custom column
    result = bta.relative_strength_index_exponential(df['close'])
    df['custom_relative_strength_index_exponential'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.relative_strength_index_exponential(df['close']).rename('relative_strength_index_exponential_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.relative_strength_index_exponential()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'rsx']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_strength_index_exponential", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run RSX through the shared indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["relative_strength_index_exponential"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
