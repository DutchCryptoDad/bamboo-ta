"""Bamboo TA calculations for evasive supertrend."""

# -*- coding: utf-8 -*-
# evasive_supertrend.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import calculate_rma, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    """Compact float formatting for deterministic column suffixes."""
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _nanmax2(a: float, b: float) -> float:
    if np.isnan(a) and np.isnan(b):
        return np.nan
    if np.isnan(a):
        return b
    if np.isnan(b):
        return a
    return max(a, b)


def _nanmin2(a: float, b: float) -> float:
    if np.isnan(a) and np.isnan(b):
        return np.nan
    if np.isnan(a):
        return b
    if np.isnan(b):
        return a
    return min(a, b)


def evasive_supertrend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    multiplier: float = 3.0,
    noise_threshold: float = 1.0,
    expansion_alpha: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Evasive SuperTrend."""
    length = max(int(length), 1)
    multiplier = max(float(multiplier), 0.1)
    noise_threshold = max(float(noise_threshold), 0.1)
    expansion_alpha = max(float(expansion_alpha), 0.0)

    min_period = length + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    src = (high + low) / 2.0

    prev_close = close.shift(1)
    tr = pd.concat(
        [
            (high - low),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = calculate_rma(tr, length)

    upper_base = src + (multiplier * atr)
    lower_base = src - (multiplier * atr)

    n = len(close)
    band_values = np.full(n, np.nan, dtype=float)
    trend_values = np.full(n, np.nan, dtype=float)
    noisy_values = np.zeros(n, dtype=int)
    trend_changed_values = np.zeros(n, dtype=int)

    current_trend = 1.0

    atr_values = atr.to_numpy()
    upper_base_values = upper_base.to_numpy()
    lower_base_values = lower_base.to_numpy()
    close_values = close.to_numpy()
    for i in range(n):
        atr_i = atr_values[i]
        upper_i = upper_base_values[i]
        lower_i = lower_base_values[i]
        close_i = close_values[i]

        prev_band = band_values[i - 1] if i > 0 else np.nan
        if np.isnan(prev_band):
            prev_band = lower_i if current_trend == 1.0 else upper_i

        is_noisy = False
        if not np.isnan(atr_i) and not np.isnan(prev_band):
            is_noisy = abs(close_i - prev_band) < (atr_i * noise_threshold)

        previous_trend = current_trend

        if current_trend == 1.0:
            if is_noisy and not np.isnan(prev_band) and not np.isnan(atr_i):
                st_band = prev_band - (atr_i * expansion_alpha)
            else:
                st_band = _nanmax2(lower_i, prev_band)

            if not np.isnan(st_band) and close_i < st_band:
                current_trend = -1.0
                st_band = upper_i
        else:
            if is_noisy and not np.isnan(prev_band) and not np.isnan(atr_i):
                st_band = prev_band + (atr_i * expansion_alpha)
            else:
                st_band = _nanmin2(upper_i, prev_band)

            if not np.isnan(st_band) and close_i > st_band:
                current_trend = 1.0
                st_band = lower_i

        band_values[i] = st_band
        trend_values[i] = current_trend
        noisy_values[i] = int(is_noisy)
        trend_changed_values[i] = int(current_trend != previous_trend)

    suffix = f"{length}_{_fmt(multiplier)}_{_fmt(noise_threshold)}_{_fmt(expansion_alpha)}"

    result = pd.DataFrame(
        {
            f"evst_band_{suffix}": pd.Series(band_values, index=close.index, dtype=float),
            f"evst_trend_{suffix}": pd.Series(trend_values, index=close.index, dtype=float),
            f"evst_is_noisy_{suffix}": pd.Series(noisy_values, index=close.index, dtype=int),
            f"evst_trend_changed_{suffix}": pd.Series(
                trend_changed_values, index=close.index, dtype=int
            ),
            f"evst_bull_signal_{suffix}": pd.Series(
                (trend_changed_values == 1) & (trend_values == 1), index=close.index, dtype=bool
            ).astype(int),
            f"evst_bear_signal_{suffix}": pd.Series(
                (trend_changed_values == 1) & (trend_values == -1), index=close.index, dtype=bool
            ).astype(int),
            f"evst_src_{suffix}": src,
            f"evst_atr_{suffix}": atr,
            f"evst_upper_base_{suffix}": upper_base,
            f"evst_lower_base_{suffix}": lower_base,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


evasive_supertrend.__doc__ = """
Name:
    Evasive SuperTrend

Description:
    Pine Script conversion of LuxAlgo's "Evasive SuperTrend".
        It extends classic SuperTrend with a noise-avoidance rule: when price gets
        too close to the active band (within `noise_threshold * ATR`), the band is
        pushed away by `expansion_alpha * ATR` to reduce whipsaws.

        Key Features:
        - ATR-based dynamic base bands from HL2
        - Adaptive noisy-zone expansion logic
        - Trend state (+1 bull / -1 bear) and flip detection
        - Bull/Bear switch signals

        Based on LuxAlgo TradingView script:
        "Evasive SuperTrend [LuxAlgo]"

Sources:
    Bamboo TA implementation in bamboo_ta.trend.evasive_supertrend. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    multiplier = max(float(multiplier), 0.1)
    noise_threshold = max(float(noise_threshold), 0.1)
    expansion_alpha = max(float(expansion_alpha), 0.0)
    min_period = length + 1
    src = (high + low) / 2.0
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    atr = calculate_rma(tr, length)

Availability:
    Leading missing rows on the default reference input: 9
    (evst_band_10_3_1_0.5, evst_atr_10_3_1_0.5, evst_upper_base_10_3_1_0.5,
    evst_lower_base_10_3_1_0.5); 0 (evst_trend_10_3_1_0.5, evst_is_noisy_10_3_1_0.5,
    evst_trend_changed_10_3_1_0.5, evst_bull_signal_10_3_1_0.5, evst_bear_signal_10_3_1_0.5,
    evst_src_10_3_1_0.5).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - multiplier (float): Scale factor for the calculated distance. Default is 3.0.
    - noise_threshold (float): Used in _fmt(noise_threshold). Default is 1.0.
    - expansion_alpha (float): Used in _fmt(expansion_alpha). Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``evst_band_10_3_1_0.5``, ``evst_trend_10_3_1_0.5``, ``evst_is_noisy_10_3_1_0.5``, ``evst_trend_changed_10_3_1_0.5``, ``evst_bull_signal_10_3_1_0.5``, ``evst_bear_signal_10_3_1_0.5``, ``evst_src_10_3_1_0.5``, ``evst_atr_10_3_1_0.5``, ``evst_upper_base_10_3_1_0.5``, ``evst_lower_base_10_3_1_0.5``.

Column meaning + practical usage:
    evst_band_10_3_1_0.5:
        evst band (Evasive SuperTrend). Access this field with result['evst_band_10_3_1_0.5'].
    evst_trend_10_3_1_0.5:
        evst trend (Evasive SuperTrend). Access this field with result['evst_trend_10_3_1_0.5'].
    evst_is_noisy_10_3_1_0.5:
        evst is noisy (Evasive SuperTrend). Access this field with
        result['evst_is_noisy_10_3_1_0.5'].
    evst_trend_changed_10_3_1_0.5:
        evst trend changed (Evasive SuperTrend). Access this field with
        result['evst_trend_changed_10_3_1_0.5'].
    evst_bull_signal_10_3_1_0.5:
        evst bull signal (Evasive SuperTrend). Access this field with
        result['evst_bull_signal_10_3_1_0.5'].
    evst_bear_signal_10_3_1_0.5:
        evst bear signal (Evasive SuperTrend). Access this field with
        result['evst_bear_signal_10_3_1_0.5'].
    evst_src_10_3_1_0.5:
        evst src (Evasive SuperTrend). Access this field with result['evst_src_10_3_1_0.5'].
    evst_atr_10_3_1_0.5:
        Average true range in price units. Use it as a volatility scale.
    evst_upper_base_10_3_1_0.5:
        evst upper base (Evasive SuperTrend). Access this field with
        result['evst_upper_base_10_3_1_0.5'].
    evst_lower_base_10_3_1_0.5:
        evst lower base (Evasive SuperTrend). Access this field with
        result['evst_lower_base_10_3_1_0.5'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['evst_band_10_3_1_0.5', 'evst_trend_10_3_1_0.5', 'evst_is_noisy_10_3_1_0.5', 'evst_trend_changed_10_3_1_0.5', 'evst_bull_signal_10_3_1_0.5', 'evst_bear_signal_10_3_1_0.5', 'evst_src_10_3_1_0.5', 'evst_atr_10_3_1_0.5', 'evst_upper_base_10_3_1_0.5', 'evst_lower_base_10_3_1_0.5']
    df[columns] = bta.evasive_supertrend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.evasive_supertrend(df['high'], df['low'], df['close'])
    df['custom_evst_band_10_3_1_0.5'] = result['evst_band_10_3_1_0.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.evasive_supertrend(df['high'], df['low'], df['close']).add_prefix('evasive_supertrend_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'evst_upper_base_10_3_1_0.5', 'evst_lower_base_10_3_1_0.5']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.evasive_supertrend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("evasive_supertrend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["evasive_supertrend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
