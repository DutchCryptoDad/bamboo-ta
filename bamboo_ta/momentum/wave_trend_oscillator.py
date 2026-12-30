"""Bamboo TA calculations for wave trend oscillator."""

# -*- coding: utf-8 -*-
# wave_trend_oscillator.py (refactored)

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def wave_trend_oscillator(
    close: pd.Series,
    n1: int = 8,
    n2: int = 12,
    smooth: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Wave Trend Oscillator."""
    min_period = max(n1, n2, smooth) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    ema_src = close.ewm(span=n1, adjust=False).mean()
    diff_series = (close - ema_src).abs()
    d = diff_series.ewm(span=n1, adjust=False).mean()
    ci = (close - ema_src) / (0.015 * d)
    tci = ci.ewm(span=n2, adjust=False).mean()
    wavetrend = tci - tci.rolling(window=smooth).mean()

    name = f"WTO_{n1}_{n2}_{smooth}"
    if prefix:
        name = f"{prefix}_{name}"
    wavetrend.name = name

    fill_value = resolve_fillna(fillna)
    wavetrend = apply_offset_and_fill(wavetrend, offset=offset, fillna=fill_value)
    return wavetrend


wave_trend_oscillator.__doc__ = """
Name:
    Wave Trend Oscillator

Description:
    WaveTrend Oscillator

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.wave_trend_oscillator. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(n1, n2, smooth) + 1
    ema_src = close.ewm(span=n1, adjust=False).mean()
    diff_series = (close - ema_src).abs()
    d = diff_series.ewm(span=n1, adjust=False).mean()
    ci = (close - ema_src) / (0.015 * d)
    tci = ci.ewm(span=n2, adjust=False).mean()
    wavetrend = tci - tci.rolling(window=smooth).mean()
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 4 leading missing rows.

Interpretation:
    Track changes in WTO_8_12_4 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - n1 (int): Used in max(n1, n2, smooth). Default is 8.
    - n2 (int): Used in max(n1, n2, smooth). Default is 12.
    - smooth (int): Used in max(n1, n2, smooth). Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``WTO_8_12_4``.

Column meaning + practical usage:
    WTO_8_12_4:
        Track changes in WTO_8_12_4 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['WTO_8_12_4'] = bta.wave_trend_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.wave_trend_oscillator(df['close'])
    df['custom_wave_trend_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.wave_trend_oscillator(df['close']).rename('wave_trend_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.wave_trend_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'WTO_8_12_4']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wave_trend_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the wave_trend_oscillator indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["wave_trend_oscillator"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
