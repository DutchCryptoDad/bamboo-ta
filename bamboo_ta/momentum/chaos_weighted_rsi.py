"""Bamboo TA calculations for chaos weighted rsi."""

# -*- coding: utf-8 -*-
# chaos_weighted_rsi.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    finalize_dataframe,
    get_offset,
    resolve_fillna,
    verify_series,
)


def _calculate_chaos(close: pd.Series, disorder_length: int) -> pd.Series:
    """Calculate normalized chaos from Sevcik-style fractal dimension estimate."""
    max_val = close.rolling(window=disorder_length).max()
    min_val = close.rolling(window=disorder_length).min()
    price_range = max_val - min_val

    segment_dx = 1.0 / (disorder_length - 1)
    segment_dx_sq = segment_dx * segment_dx

    length_series = pd.Series(0.0, index=close.index, dtype=float)
    for i in range(disorder_length - 1):
        y1 = np.where(
            price_range > 0.0,
            (close.shift(i + 1) - min_val) / price_range,
            0.5,
        )
        y2 = np.where(
            price_range > 0.0,
            (close.shift(i) - min_val) / price_range,
            0.5,
        )
        length_series += np.sqrt(np.square(y1 - y2) + segment_dx_sq)

    denom = np.log(2.0 * (disorder_length - 1))
    fdi = 1.0 + (np.log(length_series) / denom)
    chaos = ((fdi - 1.0) / 0.5).clip(lower=0.0, upper=1.0)

    return pd.Series(chaos, index=close.index, dtype=float)


def _adaptive_ema(source: pd.Series, alpha: pd.Series) -> pd.Series:
    """Pine-like adaptive EMA recurrence with variable per-bar alpha."""
    values = source.to_numpy(dtype=float)
    alphas = alpha.to_numpy(dtype=float)
    result = np.full(len(source), np.nan, dtype=float)

    previous = np.nan
    for idx in range(len(source)):
        src_val = values[idx]
        alpha_val = alphas[idx]

        if np.isnan(src_val) or np.isnan(alpha_val):
            result[idx] = np.nan
            continue

        if np.isnan(previous):
            previous = src_val
        else:
            previous = previous + alpha_val * (src_val - previous)

        result[idx] = previous

    return pd.Series(result, index=source.index, dtype=float)


def _pivot_low(series: pd.Series, strength: int) -> pd.Series:
    """Pivot-low value emitted on confirmation bar, matching ta.pivotlow timing."""
    window = (2 * strength) + 1
    lows = series.rolling(window=window, center=True).min()
    pivot_centered = series.where(series.eq(lows))
    return pivot_centered.shift(strength)


def _pivot_high(series: pd.Series, strength: int) -> pd.Series:
    """Pivot-high value emitted on confirmation bar, matching ta.pivothigh timing."""
    window = (2 * strength) + 1
    highs = series.rolling(window=window, center=True).max()
    pivot_centered = series.where(series.eq(highs))
    return pivot_centered.shift(strength)


def _detect_divergences(
    wrsi: pd.Series,
    high: pd.Series,
    low: pd.Series,
    strength: int,
) -> tuple[pd.Series, pd.Series]:
    """Detect regular bullish/bearish divergences on confirmed pivot events."""
    pivot_low = _pivot_low(wrsi, strength)
    pivot_high = _pivot_high(wrsi, strength)

    wrsi_pivot_value = wrsi.shift(strength)
    low_pivot_price = low.shift(strength)
    high_pivot_price = high.shift(strength)

    bull_div = np.zeros(len(wrsi), dtype=bool)
    bear_div = np.zeros(len(wrsi), dtype=bool)

    last_wrsi_low = np.nan
    last_price_low = np.nan
    last_wrsi_high = np.nan
    last_price_high = np.nan

    pivot_low_values = pivot_low.to_numpy()
    wrsi_pivot_array = wrsi_pivot_value.to_numpy()
    low_pivot_price_values = low_pivot_price.to_numpy()
    pivot_high_values = pivot_high.to_numpy()
    high_pivot_price_values = high_pivot_price.to_numpy()
    for idx in range(len(wrsi)):
        if not np.isnan(pivot_low_values[idx]):
            curr_wrsi_low = wrsi_pivot_array[idx]
            curr_price_low = low_pivot_price_values[idx]
            if (
                not np.isnan(last_wrsi_low)
                and curr_wrsi_low > last_wrsi_low
                and curr_price_low < last_price_low
            ):
                bull_div[idx] = True

            last_wrsi_low = curr_wrsi_low
            last_price_low = curr_price_low

        if not np.isnan(pivot_high_values[idx]):
            curr_wrsi_high = wrsi_pivot_array[idx]
            curr_price_high = high_pivot_price_values[idx]
            if (
                not np.isnan(last_wrsi_high)
                and curr_wrsi_high < last_wrsi_high
                and curr_price_high > last_price_high
            ):
                bear_div[idx] = True

            last_wrsi_high = curr_wrsi_high
            last_price_high = curr_price_high

    return (
        pd.Series(bull_div, index=wrsi.index, dtype=bool),
        pd.Series(bear_div, index=wrsi.index, dtype=bool),
    )


def chaos_weighted_rsi(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    rsi_length: int = 14,
    disorder_length: int = 20,
    sensitivity: float = 1.0,
    divergence_strength: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Calculate Chaos Weighted RSI."""
    min_period = max(rsi_length + 1, disorder_length, (2 * divergence_strength) + 1)

    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    chaos = _calculate_chaos(close, disorder_length)

    base_alpha = 1.0 / rsi_length
    adjusted_alpha = (base_alpha * np.power(1.0 - chaos, sensitivity)).clip(lower=0.001, upper=1.0)

    change = close.diff()
    gain = change.clip(lower=0.0)
    loss = (-change).clip(lower=0.0)

    avg_gain = _adaptive_ema(gain, adjusted_alpha)
    avg_loss = _adaptive_ema(loss, adjusted_alpha)

    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    wrsi = 100.0 - (100.0 / (1.0 + rs))
    wrsi = wrsi.where(avg_loss != 0.0, 100.0)

    bull_div, bear_div = _detect_divergences(wrsi, high, low, divergence_strength)

    sensitivity_label = (
        str(int(sensitivity)) if float(sensitivity).is_integer() else str(sensitivity)
    )
    suffix = f"{rsi_length}_{disorder_length}_{sensitivity_label}_{divergence_strength}"

    result = pd.DataFrame(
        {
            f"CWRSI_{suffix}": wrsi,
            f"CWRSI_CHAOS_{suffix}": chaos,
            f"CWRSI_ALPHA_{suffix}": adjusted_alpha,
            f"CWRSI_BULL_DIV_{suffix}": bull_div.astype(int),
            f"CWRSI_BEAR_DIV_{suffix}": bear_div.astype(int),
        },
        index=close.index,
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    fill_value = resolve_fillna(fillna)
    result.iloc[:, 0] = apply_offset_and_fill(result.iloc[:, 0], offset=offset, fillna=fill_value)
    result.iloc[:, 1:] = finalize_dataframe(result.iloc[:, 1:], offset=offset, fillna=fillna)

    return result


chaos_weighted_rsi.__doc__ = """
Name:
    Chaos Weighted RSI

Description:
    Pine Script conversion of LuxAlgo's "Chaos Weighted RSI" concept.
        The indicator builds a Sevcik-style Fractal Dimension-based chaos score,
        uses that score to modulate RSI smoothing alpha, and then computes an
        adaptive RSI line. It also detects regular bullish and bearish divergences
        from confirmed WRSI pivots.

        Key Features:
        - Fractal-dimension disorder (chaos) estimator normalized to [0, 1]
        - Adaptive EMA smoothing of gains/losses using chaos-modulated alpha
        - Weighted RSI oscillator in [0, 100]
        - Confirmed-pivot divergence flags (regular bull/bear)

        Based on LuxAlgo TradingView script:
        "Chaos Weighted RSI [LuxAlgo]"

Formula:
    1. Compute chaos from normalized fractal path length over `disorder_length`.
        2. `adjusted_alpha = (1 / rsi_length) * (1 - chaos) ** sensitivity`, clamped to [0.001, 1.0].
        3. Smooth gain/loss with adaptive EMA recurrence.
        4. `wrsi = 100 - 100 / (1 + avg_gain / avg_loss)` with Pine-compatible zero-loss handling.
        5. Detect regular divergence on confirmed pivot highs/lows of WRSI.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.chaos_weighted_rsi. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 1
    (CWRSI_14_20_1_20); 0 (CWRSI_CHAOS_14_20_1_20, CWRSI_ALPHA_14_20_1_20,
    CWRSI_BULL_DIV_14_20_1_20, CWRSI_BEAR_DIV_14_20_1_20).

Interpretation:
    Read CWRSI_14_20_1_20 alongside CWRSI_CHAOS_14_20_1_20 on the same row. The individual
    fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - rsi_length (int): RSI window in bars. Default is 14.
    - disorder_length (int): DISORDER window in bars. Default is 20.
    - sensitivity (float): Used in np.power(1.0 - chaos, sensitivity). Default is 1.0.
    - divergence_strength (int): Used in 2 * divergence_strength. Default is 20.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``CWRSI_14_20_1_20``, ``CWRSI_CHAOS_14_20_1_20``, ``CWRSI_ALPHA_14_20_1_20``, ``CWRSI_BULL_DIV_14_20_1_20``, ``CWRSI_BEAR_DIV_14_20_1_20``.

Column meaning + practical usage:
    CWRSI_14_20_1_20:
        CWRSI (Chaos Weighted RSI). Access this field with result['CWRSI_14_20_1_20'].
    CWRSI_CHAOS_14_20_1_20:
        CWRSI CHAOS (Chaos Weighted RSI). Access this field with
        result['CWRSI_CHAOS_14_20_1_20'].
    CWRSI_ALPHA_14_20_1_20:
        CWRSI ALPHA (Chaos Weighted RSI). Access this field with
        result['CWRSI_ALPHA_14_20_1_20'].
    CWRSI_BULL_DIV_14_20_1_20:
        CWRSI BULL DIV (Chaos Weighted RSI). Access this field with
        result['CWRSI_BULL_DIV_14_20_1_20'].
    CWRSI_BEAR_DIV_14_20_1_20:
        CWRSI BEAR DIV (Chaos Weighted RSI). Access this field with
        result['CWRSI_BEAR_DIV_14_20_1_20'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['CWRSI_14_20_1_20', 'CWRSI_CHAOS_14_20_1_20', 'CWRSI_ALPHA_14_20_1_20', 'CWRSI_BULL_DIV_14_20_1_20', 'CWRSI_BEAR_DIV_14_20_1_20']
    df[columns] = bta.chaos_weighted_rsi(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.chaos_weighted_rsi(df['high'], df['low'], df['close'])
    df['custom_CWRSI_14_20_1_20'] = result['CWRSI_14_20_1_20']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.chaos_weighted_rsi(df['high'], df['low'], df['close']).add_prefix('chaos_weighted_rsi_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'CWRSI_14_20_1_20']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.chaos_weighted_rsi()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chaos_weighted_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/pine-script-reference/v6/
"""


def test():
    """Chaos Weighted RSI."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["chaos_weighted_rsi"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
