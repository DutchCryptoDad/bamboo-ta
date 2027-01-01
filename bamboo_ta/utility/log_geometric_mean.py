"""Bamboo TA calculations for log geometric mean."""

# -*- coding: utf-8 -*-
# log_geometric_mean.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def log_geometric_mean(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Logarithmic Geometric Mean."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    def _calc(window: np.ndarray) -> float:
        if len(window) < min_periods:
            return np.nan
        n = len(window)
        if n < 2:
            return 0.0
        adjusted = np.where(np.isnan(window), 0.0, window) + 1
        if (adjusted > 0).all():
            return float(np.exp(np.log(adjusted).sum() / n) - 1)
        return np.nan

    result = close.rolling(window=length, min_periods=1).apply(_calc, raw=True)
    result.loc[result.index[: min_periods - 1]] = np.nan

    name = f"log_gmean_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


log_geometric_mean.__doc__ = """
Name:
    Logarithmic Geometric Mean

Description:
    Computes ``exp(mean(log(x))) - 1`` over a rolling window. Matches the legacy
        zero-adjusted behavior by adding 1 when zeros are present.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.log_geometric_mean. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length
    adjusted = np.where(np.isnan(window), 0.0, window) + 1
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 29 leading missing rows.

Interpretation:
    Track changes in log_gmean_30 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Minimum observations required for a valid window. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``log_gmean_30``.

Column meaning + practical usage:
    log_gmean_30:
        Track changes in log_gmean_30 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['log_gmean_30'] = bta.log_geometric_mean(df['close'])

    # Method 2: Named result and custom column
    result = bta.log_geometric_mean(df['close'])
    df['custom_log_geometric_mean'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.log_geometric_mean(df['close']).rename('log_geometric_mean_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.log_geometric_mean()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'log_gmean_30']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("log_geometric_mean", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for log_geometric_mean."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["log_geometric_mean"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
