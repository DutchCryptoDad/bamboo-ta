# -*- coding: utf-8 -*-
# nadaraya_watson_smoothers.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def nadaraya_watson_smoothers(
    close: pd.Series,
    *series_args: pd.Series,
    high: pd.Series | None = None,
    low: pd.Series | None = None,
    bandwidth: float = 8.0,
    repaint: bool = True,
    lookback: int = 500,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Nadaraya-Watson Smoothers."""
    lookback = max(int(lookback), 1)
    offset = get_offset(offset)

    if series_args and high is None and low is None:
        if len(series_args) >= 2:
            high = close
            low = series_args[0]
            close = series_args[1]
        elif len(series_args) == 1:
            high = close
            close = series_args[0]

    close = verify_series(close, lookback)
    if close is None:
        return None

    src = close
    source = src.values
    n = len(source)
    nwe_values = np.full(n, np.nan)
    trend_direction = np.full(n, np.nan)
    reversal_signals = np.zeros(n)

    def gaussian_kernel(x, h):
        return np.exp(-(x**2) / (h**2 * 2))

    if repaint:
        for i in range(n):
            sum_weighted = 0.0
            sum_weights = 0.0
            max_lookback = min(lookback, i + 1)
            for j in range(max_lookback):
                weight = gaussian_kernel(j, bandwidth)
                sum_weighted += source[i - j] * weight
                sum_weights += weight
            if sum_weights > 0:
                nwe_values[i] = sum_weighted / sum_weights
    else:
        coefs = np.array([gaussian_kernel(i, bandwidth) for i in range(lookback)])
        den = np.sum(coefs)
        for i in range(n):
            sum_weighted = 0.0
            max_lookback = min(lookback, i + 1)
            for j in range(max_lookback):
                sum_weighted += source[i - j] * coefs[j]
            if den > 0:
                nwe_values[i] = sum_weighted / den

    for i in range(1, n):
        if not np.isnan(nwe_values[i]) and not np.isnan(nwe_values[i - 1]):
            if nwe_values[i] > nwe_values[i - 1]:
                trend_direction[i] = 1
            elif nwe_values[i] < nwe_values[i - 1]:
                trend_direction[i] = -1
            else:
                trend_direction[i] = 0

    prev_direction = 0
    for i in range(1, n):
        if not np.isnan(trend_direction[i]):
            current_direction = trend_direction[i]
            if prev_direction != 0 and current_direction != 0:
                if prev_direction != current_direction:
                    reversal_signals[i] = 1 if current_direction == 1 else -1
            prev_direction = current_direction

    columns = {
        "nwe": pd.Series(nwe_values, index=close.index),
        "nwe_trend": pd.Series(trend_direction, index=close.index),
        "nwe_reversal": pd.Series(reversal_signals, index=close.index),
    }
    columns["nwe_bullish"] = columns["nwe"].where(columns["nwe_trend"] == 1)
    columns["nwe_bearish"] = columns["nwe"].where(columns["nwe_trend"] == -1)

    ordered_cols = [
        "nwe",
        "nwe_trend",
        "nwe_reversal",
        "nwe_bullish",
        "nwe_bearish",
    ]
    result = pd.DataFrame({col: columns[col] for col in ordered_cols}, index=close.index)

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_columns = [
        col for col in result.columns if result[col].dtype == object
    ]
    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=string_columns,
    )
    return result


nadaraya_watson_smoothers.__doc__ = """
Name:
    Nadaraya-Watson Smoothers

Description:
    Gaussian kernel regression smoother supporting repaint/non-repaint modes, plus trend
        direction and reversal detection.

Parameters:
    - close (pandas.Series): Closing prices.
    - high (pandas.Series | None): High prices. Default is None.
    - low (pandas.Series | None): Low prices. Default is None.
    - bandwidth (float): Controls the bandwidth calculation. Default is 8.0.
    - repaint (bool): Controls the repaint calculation. Default is True.
    - lookback (int): Controls the lookback calculation. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``nwe``, ``nwe_trend``, ``nwe_reversal``, ``nwe_bullish``, ``nwe_bearish``.

Column meaning + practical usage:
    nwe:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_trend:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_reversal:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_bullish:
        Output component; interpret its level or state using the Description and Formula above.
    nwe_bearish:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['nwe', 'nwe_trend', 'nwe_reversal', 'nwe_bullish', 'nwe_bearish']
    df[columns] = bta.nadaraya_watson_smoothers(df['close'])

    # Method 2: Named result and individual column access
    result = bta.nadaraya_watson_smoothers(df['close'])
    df['custom_nwe'] = result['nwe']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.nadaraya_watson_smoothers(df['close']).add_prefix('nadaraya_watson_smoothers_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.nadaraya_watson_smoothers()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'nwe']].dropna()

More info:
    Repository-specific implementation; see this module for calculation details.
"""

def test():
    """Test function for the nadaraya_watson_smoothers indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()['nadaraya_watson_smoothers'])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
