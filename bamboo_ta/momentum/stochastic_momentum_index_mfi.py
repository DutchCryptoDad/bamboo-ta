"""Bamboo TA calculations for stochastic momentum index mfi."""

# -*- coding: utf-8 -*-
# Canonical public implementation of stochastic_momentum_index_mfi.
import pandas as pd
import numpy as np
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def stochastic_momentum_index_mfi(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    mfi_source: str = "close",  # kept for API compatibility
    mfi_length: int = 13,
    smi_k_length: int = 13,
    smi_d_length: int = 5,
    signal_length: int = 5,
    ma_type_smi: int = 18,
    ma_type_signal: int = 18,
    dynamic_zone_sample_length: int = 50,
    dynamic_zone_percentile_above: float = 90.0,
    dynamic_zone_percentile_below: float = 90.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
    *,
    variant: str = "legacy",
) -> pd.DataFrame:
    """Stochastic Momentum Index of Money Flow Index (SMI MFI)."""
    if variant not in ("legacy", "pine", "double"):
        raise ValueError("variant must be legacy, pine or double")
    if variant != "legacy":
        if (
            min(mfi_length, smi_k_length, smi_d_length, signal_length, dynamic_zone_sample_length)
            < 1
        ):
            raise ValueError("Lengths must be positive")
        if (
            not 0 <= dynamic_zone_percentile_above <= 100
            or not 0 <= dynamic_zone_percentile_below <= 100
        ):
            raise ValueError("Percentiles must be between 0 and 100")
        if any(kind not in (18, 28, 44, 45, 58, 59) for kind in (ma_type_smi, ma_type_signal)):
            raise ValueError("Unknown moving average type")
    min_period = max(
        mfi_length,
        smi_k_length,
        smi_d_length,
        signal_length,
        dynamic_zone_sample_length,
    )
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if any(series is None for series in (high, low, close, volume)):
        return None

    df_copy = pd.DataFrame(
        {
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )

    def get_moving_average(series: pd.Series, length: int, ma_type: int) -> pd.Series:
        if ma_type == 18:  # EMA
            return series.ewm(span=length, adjust=False).mean()
        if ma_type == 28:  # HMA
            half_length = max(int(length / 2), 1)
            sqrt_length = int(np.sqrt(length)) if variant == "legacy" else round(np.sqrt(length))

            weights_half = np.arange(1, half_length + 1)
            wma_half = series.rolling(window=half_length).apply(
                lambda x: np.sum(x * weights_half) / np.sum(weights_half), raw=True
            )

            weights_full = np.arange(1, length + 1)
            wma_full = series.rolling(window=length).apply(
                lambda x: np.sum(x * weights_full) / np.sum(weights_full), raw=True
            )

            hull_values = 2 * wma_half - wma_full

            weights_sqrt = np.arange(1, sqrt_length + 1)
            return hull_values.rolling(window=sqrt_length).apply(
                lambda x: np.sum(x * weights_sqrt) / np.sum(weights_sqrt), raw=True
            )
        if ma_type in (45, 59):  # RMA / Welles Wilder
            if variant != "legacy":
                return seeded_rma(series, length)
            alpha = 1.0 / length
            return series.ewm(alpha=alpha, adjust=False).mean()
        if ma_type == 44:  # SMA
            return series.rolling(window=length).mean()
        if ma_type == 58:  # WMA
            weights = np.arange(1, length + 1)
            return series.rolling(window=length).apply(
                lambda x: np.sum(x * weights) / np.sum(weights), raw=True
            )

        return series.ewm(span=length, adjust=False).mean()

    def calculate_smi_mfi():
        typical_price = (df_copy["high"] + df_copy["low"] + df_copy["close"]) / 3.0

        up_down = np.where(
            typical_price > typical_price.shift(1),
            1,
            np.where(typical_price < typical_price.shift(1), -1, 0),
        )

        mfr = typical_price * df_copy["volume"] * up_down

        n_positive_mf = mfr.rolling(window=mfi_length, min_periods=1).apply(
            lambda x: np.sum(np.where(x >= 0.0, x, 0.0)), raw=True
        )
        n_negative_mf = abs(
            mfr.rolling(window=mfi_length, min_periods=1).apply(
                lambda x: np.sum(np.where(x < 0.0, x, 0.0)), raw=True
            )
        )

        mfi_ratio = n_positive_mf / (n_negative_mf + 1e-10)
        mfi = 100 - (100 / (1 + mfi_ratio))

        mfi_highest = mfi.rolling(window=smi_k_length, min_periods=1).max()
        mfi_lowest = mfi.rolling(window=smi_k_length, min_periods=1).min()
        mfi_range = mfi_highest - mfi_lowest
        mfi_midpoint = (mfi_highest + mfi_lowest) / 2

        smi_raw = np.where(mfi_range > 0, 100 * (mfi - mfi_midpoint) / mfi_range, 0.0)
        smi_series = pd.Series(smi_raw, index=df_copy.index)

        smi = get_moving_average(smi_series, smi_d_length, ma_type_smi)
        signal = get_moving_average(smi, signal_length, ma_type_signal)

        return smi, signal

    if variant == "legacy":
        smi_mfi, signal = calculate_smi_mfi()
    else:
        if mfi_source == "hlc3":
            source = (high + low + close) / 3.0
        elif mfi_source in ("close", "high", "low"):
            source = df_copy[mfi_source]
        else:
            raise ValueError("mfi_source must be close, high, low or hlc3")
        change = source.diff()
        flow = source * volume
        up = flow.where(change > 0, 0.0).rolling(mfi_length).sum()
        down = flow.where(change < 0, 0.0).rolling(mfi_length).sum()
        mfi = 100 * up / (up + down).replace(0, np.nan)
        window = mfi.rolling(smi_k_length, min_periods=1 if variant == "pine" else smi_k_length)
        top, bottom = window.max(), window.min()
        distance = mfi - (top + bottom) / 2
        width = top - bottom

        def smooth(values: pd.Series) -> pd.Series:
            return get_moving_average(values, smi_d_length, ma_type_smi)

        if variant == "pine":
            raw = (100 * distance / width.replace(0, np.nan)).where(width > 0, 0.0)
            smi_mfi = smooth(raw)
        else:
            denominator = smooth(smooth(width))
            smi_mfi = 200 * smooth(smooth(distance)) / denominator.replace(0, np.nan)
        signal = get_moving_average(smi_mfi, signal_length, ma_type_signal)
    histogram = smi_mfi - signal

    def percentile_nearest_rank(series: pd.Series, length: int, percentile: float) -> pd.Series:
        if variant != "legacy":
            rank = max(1, int(np.ceil(length * percentile / 100)))
            q = (rank - 1) / max(1, length - 1)
            return series.rolling(length).quantile(q, interpolation="nearest")
        # Wait for a full positional window, then ignore missing observations
        # inside it, just as Series.quantile does on the original slice.
        result = series.rolling(length, min_periods=1).quantile(
            percentile / 100.0, interpolation="nearest"
        )
        result.iloc[: length - 1] = np.nan
        return result

    dynamic_zone_above = percentile_nearest_rank(
        smi_mfi, dynamic_zone_sample_length, dynamic_zone_percentile_above
    )
    dynamic_zone_below = percentile_nearest_rank(
        smi_mfi, dynamic_zone_sample_length, 100 - dynamic_zone_percentile_below
    )
    dynamic_zone_center = percentile_nearest_rank(smi_mfi, dynamic_zone_sample_length, 50.0)

    threshold = 40.0 if variant == "pine" else 30.0
    static_overbought = pd.Series(threshold, index=df_copy.index, dtype=float)
    static_oversold = pd.Series(-threshold, index=df_copy.index, dtype=float)

    if variant == "legacy":
        smi_mfi = smi_mfi.round(9)
        signal = signal.round(9)
        histogram = histogram.round(9)
        dynamic_zone_above = dynamic_zone_above.round(9)
        dynamic_zone_below = dynamic_zone_below.round(9)
        dynamic_zone_center = dynamic_zone_center.round(9)

    base_name = f"SMIMFI_{mfi_length}_{smi_k_length}_{smi_d_length}_{signal_length}"
    columns = {
        base_name: smi_mfi,
        f"{base_name}_SIGNAL": signal,
        f"{base_name}_HIST": histogram,
        f"{base_name}_DZ_ABOVE_{dynamic_zone_sample_length}": dynamic_zone_above,
        f"{base_name}_DZ_BELOW_{dynamic_zone_sample_length}": dynamic_zone_below,
        f"{base_name}_DZ_CENTER_{dynamic_zone_sample_length}": dynamic_zone_center,
        f"{base_name}_OVERBOUGHT": static_overbought,
        f"{base_name}_OVERSOLD": static_oversold,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


stochastic_momentum_index_mfi.__doc__ = """
Name:
    Stochastic Momentum Index of Money Flow Index (SMI MFI)

Description:
    Combines Money Flow Index dynamics with a smoothed stochastic momentum
    calculation and dynamic zones. This Series-first function is the canonical
    public implementation owned and exported by ``bamboo_ta.momentum``. It
    returns the oscillator, signal, histogram, dynamic-zone bounds, and static
    thresholds.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.stochastic_momentum_index_mfi. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(mfi_length, smi_k_length, smi_d_length, signal_length, dynamic_zone_sample_length)
    half_length = max(int(length / 2), 1)
    sqrt_length = int(np.sqrt(length)) if variant == 'legacy' else round(np.sqrt(length))
    weights_half = np.arange(1, half_length + 1)
    wma_half = series.rolling(window=half_length).apply(lambda x: np.sum(x * weights_half) / np.sum(weights_half), raw=True)
    weights_full = np.arange(1, length + 1)
    wma_full = series.rolling(window=length).apply(lambda x: np.sum(x * weights_full) / np.sum(weights_full), raw=True)
    hull_values = 2 * wma_half - wma_full

Availability:
    Leading missing rows on the default reference input: 0
    (SMIMFI_13_13_5_5, SMIMFI_13_13_5_5_SIGNAL, SMIMFI_13_13_5_5_HIST,
    SMIMFI_13_13_5_5_OVERBOUGHT, SMIMFI_13_13_5_5_OVERSOLD); 49 (SMIMFI_13_13_5_5_DZ_ABOVE_50,
    SMIMFI_13_13_5_5_DZ_BELOW_50, SMIMFI_13_13_5_5_DZ_CENTER_50).

Interpretation:
    Read SMIMFI_13_13_5_5 alongside SMIMFI_13_13_5_5_SIGNAL on the same row. The individual
    fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - variant (str): Default 'legacy' preserves HLC3, rounding and interpolated ranks.
      'pine' follows DCD v6 with one smoothed 100 * distance / range (zero
      for unavailable or flat ranges) and +/-40 lines. 'double' uses 200 times
      the ratio of separately twice-smoothed distance and range after full
      MFI and stochastic windows. Zero denominators are undefined. Both use
      nearest ranks after a complete zone window and smooth the signal once.
    - mfi_source (str): close, high, low or hlc3 outside legacy mode. Default is 'close'.
    - mfi_length (int): MFI window in bars. Default is 13.
    - smi_k_length (int): SMI K window in bars. Default is 13.
    - smi_d_length (int): SMI D window in bars. Default is 5.
    - signal_length (int): SIGNAL window in bars. Default is 5.
    - ma_type_smi (int): Used in get_moving_average(values, smi_d_length, ma_type_smi). Default is 18.
    - ma_type_signal (int): Used in get_moving_average(smi, signal_length, ma_type_signal). Default is 18.
    - dynamic_zone_sample_length (int): DYNAMIC ZONE SAMPLE window in bars. Default is 50.
    - dynamic_zone_percentile_above (float): Used in 0 <= dynamic_zone_percentile_above <= 100. Default is 90.0.
    - dynamic_zone_percentile_below (float): Used in 100 - dynamic_zone_percentile_below. Default is 90.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``SMIMFI_13_13_5_5``, ``SMIMFI_13_13_5_5_SIGNAL``, ``SMIMFI_13_13_5_5_HIST``, ``SMIMFI_13_13_5_5_DZ_ABOVE_50``, ``SMIMFI_13_13_5_5_DZ_BELOW_50``, ``SMIMFI_13_13_5_5_DZ_CENTER_50``, ``SMIMFI_13_13_5_5_OVERBOUGHT``, ``SMIMFI_13_13_5_5_OVERSOLD``.

Column meaning + practical usage:
    SMIMFI_13_13_5_5:
        SMIMFI (Stochastic Momentum Index of Money Flow Index (SMI MFI)). Access this field with
        result['SMIMFI_13_13_5_5'].
    SMIMFI_13_13_5_5_SIGNAL:
        SMIMFI 13 13 5 5 SIGNAL (Stochastic Momentum Index of Money Flow Index (SMI MFI)).
        Access this field with result['SMIMFI_13_13_5_5_SIGNAL'].
    SMIMFI_13_13_5_5_HIST:
        SMIMFI 13 13 5 5 HIST (Stochastic Momentum Index of Money Flow Index (SMI MFI)). Access
        this field with result['SMIMFI_13_13_5_5_HIST'].
    SMIMFI_13_13_5_5_DZ_ABOVE_50:
        SMIMFI 13 13 5 5 DZ ABOVE (Stochastic Momentum Index of Money Flow Index (SMI MFI)).
        Access this field with result['SMIMFI_13_13_5_5_DZ_ABOVE_50'].
    SMIMFI_13_13_5_5_DZ_BELOW_50:
        SMIMFI 13 13 5 5 DZ BELOW (Stochastic Momentum Index of Money Flow Index (SMI MFI)).
        Access this field with result['SMIMFI_13_13_5_5_DZ_BELOW_50'].
    SMIMFI_13_13_5_5_DZ_CENTER_50:
        SMIMFI 13 13 5 5 DZ CENTER (Stochastic Momentum Index of Money Flow Index (SMI MFI)).
        Access this field with result['SMIMFI_13_13_5_5_DZ_CENTER_50'].
    SMIMFI_13_13_5_5_OVERBOUGHT:
        Upper extreme condition. Check transitions into and out of the zone.
    SMIMFI_13_13_5_5_OVERSOLD:
        Lower extreme condition. Check transitions into and out of the zone.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['SMIMFI_13_13_5_5', 'SMIMFI_13_13_5_5_SIGNAL', 'SMIMFI_13_13_5_5_HIST', 'SMIMFI_13_13_5_5_DZ_ABOVE_50', 'SMIMFI_13_13_5_5_DZ_BELOW_50', 'SMIMFI_13_13_5_5_DZ_CENTER_50', 'SMIMFI_13_13_5_5_OVERBOUGHT', 'SMIMFI_13_13_5_5_OVERSOLD']
    df[columns] = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume'])
    df['custom_SMIMFI_13_13_5_5'] = result['SMIMFI_13_13_5_5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.stochastic_momentum_index_mfi(df['high'], df['low'], df['close'], df['volume']).add_prefix('stochastic_momentum_index_mfi_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'SMIMFI_13_13_5_5']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.stochastic_momentum_index_mfi()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_momentum_index_mfi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific canonical implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the stochastic_momentum_index_mfi indicator.
    """
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["stochastic_momentum_index_mfi"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
