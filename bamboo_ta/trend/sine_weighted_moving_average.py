"""Bamboo TA calculations for sine weighted moving average."""

# -*- coding: utf-8 -*-
# sine_weighted_moving_average.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def sine_weighted_moving_average(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Sine Weighted Moving Average (SINWMA)."""
    if length <= 0:
        raise ValueError("length must be greater than 0")

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    weights = np.array([np.sin((i + 1) * np.pi / (length + 1)) for i in range(length)], dtype=float)
    weights = weights / weights.sum()

    def _calc(window: np.ndarray) -> float:
        return float(np.dot(weights, window))

    sinwma = close.rolling(window=length).apply(_calc, raw=True)
    sinwma.name = "sinwma"

    if prefix:
        sinwma.name = f"{prefix}_{sinwma.name}"

    fill_value = resolve_fillna(fillna)
    sinwma = apply_offset_and_fill(sinwma, offset=offset, fillna=fill_value)
    return sinwma


sine_weighted_moving_average.__doc__ = """
Name:
    Sine Weighted Moving Average (SINWMA)

Description:
    The Sine Weighted Moving Average applies weights based on a sine wave pattern,
        giving smooth, progressive emphasis to the middle of the lookback period while
        reducing influence of the oldest and newest values. This creates a unique
        weighting distribution that can help identify trends with reduced noise.

Formula:
    For each position i in the lookback window (0 to length-1):
        weight(i) = sin((i + 1) × π / (length + 1))
        Normalized weights sum to 1.0
        SINWMA = Σ(price(i) × weight(i))
        Interpretation:
        - Trend Smoothing: SINWMA provides smoother trend lines than SMA due to sine weighting
        - Middle Emphasis: Values in the middle of the period receive highest weight
        - Noise Reduction: Sine weighting reduces impact of outliers at period extremes
        - Trend Following: Use crossovers with price or other MAs for trend signals
        - Unique Response: Different weight distribution than linear or exponential MAs
        The sine weighting creates a bell-curve-like distribution of importance across
        the lookback period, offering a balanced alternative to other weighted averages.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.sine_weighted_moving_average. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 13 leading missing rows.

Interpretation:
    Track changes in sinwma between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``sinwma``.

Column meaning + practical usage:
    sinwma:
        Track changes in sinwma between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['sinwma'] = bta.sine_weighted_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.sine_weighted_moving_average(df['close'])
    df['custom_sine_weighted_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.sine_weighted_moving_average(df['close']).rename('sine_weighted_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.sine_weighted_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'sinwma']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("sine_weighted_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Advanced moving average technique
        Mathematical variation of weighted moving averages
"""


def test():
    """Test function for the sine_weighted_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["sine_weighted_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
