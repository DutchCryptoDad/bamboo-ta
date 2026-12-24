# -*- coding: utf-8 -*-
# kurtosis.py
import math

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def kurtosis(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Kurtosis."""
    length = int(length) if length and length > 0 else 30
    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    def unbiased_excess_kurtosis(values: np.ndarray) -> float:
        finite = values.tolist() if min_periods == length else values[np.isfinite(values)].tolist()
        count = len(finite)
        if count < 4:
            return np.nan
        mean = math.fsum(finite) / count
        deviations = [value - mean for value in finite]
        moment_2 = math.fsum(value * value for value in deviations)
        if moment_2 == 0.0:
            return np.nan
        moment_4 = math.fsum(value**4 for value in deviations)
        numerator = count * (count + 1) * (count - 1)
        denominator = (count - 2) * (count - 3)
        return (
            (numerator / denominator) * (moment_4 / (moment_2 * moment_2))
            - (3 * (count - 1) ** 2) / denominator
        )

    # pandas' online rolling-kurtosis kernel changed numerically between 2.x
    # and 3.x.  The analytical unbiased Fisher estimator is deterministic
    # across supported pandas versions and matches scipy.stats.kurtosis.
    result = close.rolling(window=length, min_periods=min_periods).apply(
        unbiased_excess_kurtosis,
        raw=True,
    )

    name = "kurtosis"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


kurtosis.__doc__ = """
Name:
    Kurtosis

Description:
    Rolling kurtosis (tail heaviness) computed over a sliding window.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``kurtosis``.

Column meaning + practical usage:
    kurtosis:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['kurtosis'] = bta.kurtosis(df['close'])

    # Method 2: Named result and custom column
    result = bta.kurtosis(df['close'])
    df['custom_kurtosis'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.kurtosis(df['close']).rename('kurtosis_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.kurtosis()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'kurtosis']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the kurtosis indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['kurtosis'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
