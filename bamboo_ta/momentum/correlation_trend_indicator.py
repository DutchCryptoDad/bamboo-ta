"""Bamboo TA calculations for correlation trend indicator."""

# -*- coding: utf-8 -*-
# correlation_trend_indicator.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def correlation_trend_indicator(
    close: pd.Series,
    length: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Correlation Trend Indicator."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None  # Insufficient data

    def correlations(rows: np.ndarray) -> np.ndarray:
        # Match corrcoef's covariance, normalization order and clipping.
        pairs = np.empty((len(rows), 2, length))
        pairs[:, 0] = np.arange(length)
        pairs[:, 1] = rows
        pairs -= pairs.mean(axis=2, keepdims=True)
        covariance = (pairs @ pairs.transpose(0, 2, 1)) * (1.0 / (length - 1))
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = covariance[:, 0, 1] / np.sqrt(covariance[:, 0, 0])
            return np.clip(ratio / np.sqrt(covariance[:, 1, 1]), -1, 1)

    if length < 2:
        result = pd.Series(np.nan, index=close.index)
    else:
        result = _rolling_reduce(close, length, correlations)

    # Name result with parameters
    name = f"CTI_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


correlation_trend_indicator.__doc__ = """
Name:
    Correlation Trend Indicator

Description:
    The Correlation Trend Indicator (CTI) is an oscillator created by John Ehler.
        It measures how closely prices follow a straight line over a given period.
        The indicator calculates the correlation coefficient between price and time,
        resulting in values that range from -1 to 1.
        Interpretation:
        - Values near +1: Strong uptrend (prices following positively-sloping line)
        - Values near -1: Strong downtrend (prices following negatively-sloping line)
        - Values near 0: No clear trend or sideways movement (choppy/ranging market)
        The CTI can be used to identify trend strength and potential reversals when
        values reach extreme levels or change direction.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.correlation_trend_indicator. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    pairs[:, 0] = np.arange(length)
    covariance = pairs @ pairs.transpose(0, 2, 1) * (1.0 / (length - 1))
    ratio = covariance[:, 0, 1] / np.sqrt(covariance[:, 0, 0])
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 11 leading missing rows.

Interpretation:
    Track changes in CTI_12 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 12.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CTI_12``.

Column meaning + practical usage:
    CTI_12:
        Track changes in CTI_12 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CTI_12'] = bta.correlation_trend_indicator(df['close'])

    # Method 2: Named result and custom column
    result = bta.correlation_trend_indicator(df['close'])
    df['custom_correlation_trend_indicator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.correlation_trend_indicator(df['close']).rename('correlation_trend_indicator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.correlation_trend_indicator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CTI_12']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("correlation_trend_indicator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.mesasoftware.com/papers/TrendCorrelationIndicator.pdf
"""


def test():
    """
    Test function for the correlation_trend_indicator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the correlation_trend_indicator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["correlation_trend_indicator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
