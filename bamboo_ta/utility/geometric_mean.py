# -*- coding: utf-8 -*-
# geometric_mean.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def geometric_mean(
    close: pd.Series,
    length: int = 30,
    min_periods: int | None = None,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Geometric Mean."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    min_periods = int(min_periods) if min_periods and min_periods > 0 else length

    def _calc(window: pd.Series) -> float:
        if len(window) < min_periods:
            return np.nan

        series = window.copy()
        has_zero = (series == 0).any()

        if has_zero:
            adjusted = series.fillna(0) + 1
        else:
            adjusted = series

        if (adjusted > 0).all():
            gmean = adjusted.prod() ** (1 / len(series))
            return gmean if not has_zero else gmean - 1

        return np.nan

    result = close.rolling(window=length, min_periods=1).apply(_calc, raw=False)
    result.loc[result.index[: min_periods - 1]] = np.nan

    name = f"gmean_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


geometric_mean.__doc__ = """
Name:
    Geometric Mean

Description:
    Rolling geometric mean with compatibility for zero values (adds +1 when zeros
        occur in the window, mirroring the legacy implementation).

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 30.
    - min_periods (int | None): Controls the min periods calculation. Default is None.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``gmean_30``.

Column meaning + practical usage:
    gmean_30:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['gmean_30'] = bta.geometric_mean(df['close'])

    # Method 2: Named result and custom column
    result = bta.geometric_mean(df['close'])
    df['custom_geometric_mean'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.geometric_mean(df['close']).rename('geometric_mean_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.geometric_mean()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'gmean_30']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for geometric_mean."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['geometric_mean'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
