"""Bamboo TA calculations for nadaraya watson smoothers."""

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

    if not np.isfinite(bandwidth) or bandwidth <= 0:
        raise ValueError("bandwidth must be positive and finite")
    source = close.to_numpy(dtype=float)
    n = len(source)
    trend_direction = np.full(n, np.nan)
    reversal_signals = np.zeros(n)

    # Reuse each Gaussian weight across bars without allocating an n x lookback
    # matrix. Accumulate in lag order to avoid changing trend comparisons.
    weights = np.array([np.exp(-(j**2) / (bandwidth**2 * 2)) for j in range(lookback)])
    weighted = np.zeros(n)
    for lag, weight in enumerate(weights):
        weighted[lag:] += source[: n - lag] * weight

    if repaint:
        # Only the weights available so far contribute during warm-up.
        denominator = np.cumsum(weights)[np.minimum(np.arange(n), lookback - 1)]
    else:
        denominator = weights.sum()
    nwe_values = np.full(n, np.nan)
    np.divide(weighted, denominator, out=nwe_values, where=denominator > 0)

    # With a fixed divisor both samples must have a complete window.
    first_comparison = 1 if repaint else lookback
    for i in range(first_comparison, n):
        if not np.isnan(nwe_values[i]) and not np.isnan(nwe_values[i - 1]):
            # A constant input can drift by a few ulps as the divisor grows.
            scale = max(abs(nwe_values[i]), abs(nwe_values[i - 1]))
            if abs(nwe_values[i] - nwe_values[i - 1]) <= 8 * np.finfo(float).eps * scale:
                trend_direction[i] = 0
            elif nwe_values[i] > nwe_values[i - 1]:
                trend_direction[i] = 1
            else:
                trend_direction[i] = -1

    prev_direction = 0
    for i in range(1, n):
        if np.isnan(trend_direction[i]):
            prev_direction = 0
        else:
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

    string_columns = [col for col in result.columns if result[col].dtype == object]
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
    Trailing Gaussian kernel regression with two warm-up modes, plus trend
        direction and reversal detection.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.nadaraya_watson_smoothers. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    lookback = max(int(lookback), 1)
    source = close.to_numpy(dtype=float)
    weights = np.array([np.exp(-j ** 2 / (bandwidth ** 2 * 2)) for j in range(lookback)])
    denominator = np.cumsum(weights)[np.minimum(np.arange(n), lookback - 1)]
    denominator = weights.sum()
    scale = max(abs(nwe_values[i]), abs(nwe_values[i - 1]))
    columns['nwe_bullish'] = columns['nwe'].where(columns['nwe_trend'] == 1)
    columns['nwe_bearish'] = columns['nwe'].where(columns['nwe_trend'] == -1)

Availability:
    Leading missing rows on the default reference input: 0
    (nwe, nwe_reversal); 1 (nwe_trend, nwe_bullish); 12 (nwe_bearish).

Interpretation:
    Read nwe alongside nwe_trend on the same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - high (pandas.Series | None): High prices. Default is None.
    - low (pandas.Series | None): Low prices. Default is None.
    - bandwidth (float): Used in bandwidth <= 0. Default is 8.0.
    - repaint (bool): True normalizes available weights. False uses the full denominator from the start and delays trend signals until two full windows exist. Both modes use only current and past samples. Default is True.
    - lookback (int): Number of bars to examine. Default is 500.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``nwe``, ``nwe_trend``, ``nwe_reversal``, ``nwe_bullish``, ``nwe_bearish``.

Column meaning + practical usage:
    nwe:
        Calculation in local variables: pd.Series(nwe_values, index=close.index)
    nwe_trend:
        Calculation in local variables: pd.Series(trend_direction, index=close.index)
    nwe_reversal:
        Calculation in local variables: pd.Series(reversal_signals, index=close.index)
    nwe_bullish:
        nwe bullish (Nadaraya-Watson Smoothers). Access this field with result['nwe_bullish'].
    nwe_bearish:
        nwe bearish (Nadaraya-Watson Smoothers). Access this field with result['nwe_bearish'].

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

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("nadaraya_watson_smoothers", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the nadaraya_watson_smoothers indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["nadaraya_watson_smoothers"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
