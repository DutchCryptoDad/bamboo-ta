"""Bamboo TA calculations for two pole oscillator fixed."""

# -*- coding: utf-8 -*-
# two_pole_oscillator_fixed.py (refactored)

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def two_pole_oscillator_fixed(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    filter_length: int = 20,
    sma_length: int = 25,
    area_length: int = 100,
    lag_periods: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Two Pole Oscillator Fixed."""
    min_period = max(filter_length, sma_length, area_length) + lag_periods
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    sma1 = close.rolling(window=sma_length).mean()
    close_minus_sma = close - sma1
    sma_of_diff = close_minus_sma.rolling(window=sma_length).mean()
    stdev_of_diff = close_minus_sma.rolling(window=sma_length).std()
    sma_n1 = (close_minus_sma - sma_of_diff) / stdev_of_diff

    area = (high - low).rolling(window=area_length).mean()

    alpha = 2.0 / (filter_length + 1)
    smooth1 = None
    smooth2 = None
    two_p_values: list[float | None] = []

    for value in sma_n1:
        if pd.isna(value):
            two_p_values.append(None)
            continue

        if smooth1 is None:
            smooth1 = float(value)
        else:
            smooth1 = (1 - alpha) * smooth1 + alpha * value

        if smooth2 is None:
            smooth2 = float(smooth1)
        else:
            smooth2 = (1 - alpha) * smooth2 + alpha * smooth1

        two_p_values.append(smooth2)

    two_p = pd.Series(two_p_values, index=close.index)
    two_pp = two_p.shift(lag_periods)

    buy_signal = ((two_p > two_pp) & (two_p.shift(1) <= two_pp.shift(1)) & (two_p < 0)).astype(int)

    sell_signal = ((two_p < two_pp) & (two_p.shift(1) >= two_pp.shift(1)) & (two_p > 0)).astype(int)

    columns = {
        "two_pole": two_p,
        "two_pole_lagged": two_pp,
        "buy_signal": buy_signal,
        "sell_signal": sell_signal,
        "area": area,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


two_pole_oscillator_fixed.__doc__ = """
Name:
    Two Pole Oscillator Fixed

Description:
    Two-Pole Oscillator (fixed precision)

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.two_pole_oscillator_fixed. See Description
    and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(filter_length, sma_length, area_length) + lag_periods
    sma1 = close.rolling(window=sma_length).mean()
    close_minus_sma = close - sma1
    sma_of_diff = close_minus_sma.rolling(window=sma_length).mean()
    stdev_of_diff = close_minus_sma.rolling(window=sma_length).std()
    sma_n1 = (close_minus_sma - sma_of_diff) / stdev_of_diff
    area = (high - low).rolling(window=area_length).mean()
    alpha = 2.0 / (filter_length + 1)

Availability:
    Leading missing rows on the default reference input: 48
    (two_pole); 52 (two_pole_lagged); 0 (buy_signal, sell_signal); 99 (area).

Interpretation:
    Read two_pole alongside two_pole_lagged on the same row. The individual fields are
    described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - filter_length (int): FILTER window in bars. Default is 20.
    - sma_length (int): SMA window in bars. Default is 25.
    - area_length (int): AREA window in bars. Default is 100.
    - lag_periods (int): Used in two_p.shift(lag_periods). Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``two_pole``, ``two_pole_lagged``, ``buy_signal``, ``sell_signal``, ``area``.

Column meaning + practical usage:
    two_pole:
        Calculation in local variables: pd.Series(two_p_values, index=close.index)
    two_pole_lagged:
        Calculation in local variables: two_p.shift(lag_periods)
    buy_signal:
        Calculation in local variables: ((two_p > two_pp) & (two_p.shift(1) <= two_pp.shift(1)) &
        (two_p < 0)).astype(int)
    sell_signal:
        Calculation in local variables: ((two_p < two_pp) & (two_p.shift(1) >= two_pp.shift(1)) &
        (two_p > 0)).astype(int)
    area:
        Calculation in local variables: (high - low).rolling(window=area_length).mean()

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['two_pole', 'two_pole_lagged', 'buy_signal', 'sell_signal', 'area']
    df[columns] = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close'])
    df['custom_two_pole'] = result['two_pole']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.two_pole_oscillator_fixed(df['high'], df['low'], df['close']).add_prefix('two_pole_oscillator_fixed_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'two_pole']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.two_pole_oscillator_fixed()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("two_pole_oscillator_fixed", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the two_pole_oscillator_fixed indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["two_pole_oscillator_fixed"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
