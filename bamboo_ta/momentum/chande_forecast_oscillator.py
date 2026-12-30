"""Bamboo TA calculations for chande forecast oscillator."""

# -*- coding: utf-8 -*-
# chande_forecast_oscillator.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta._rolling import _linear_endpoint
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    _legacy_oscillator_result,
)


def chande_forecast_oscillator(
    close: pd.Series,
    length: int = 9,
    scalar: float = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Chande Forecast Oscillator (CFO)."""
    # Validate inputs
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    # Calculate Time Series Forecast (linear regression endpoint) for each window
    endpoint = _linear_endpoint(length)
    close_values = close.to_numpy()
    forecasts = np.full(len(close), np.nan)
    for i in range(length - 1, len(close)):
        forecasts[i] = endpoint(close_values[i - length + 1 : i + 1])
    tsf = pd.Series(forecasts, index=close.index)

    result = scalar * (close - tsf) / close

    # Name result with parameters
    name = f"CFO_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    return _legacy_oscillator_result(result, offset, fillna)


chande_forecast_oscillator.__doc__ = """
Name:
    Chande Forecast Oscillator (CFO)

Description:
    The Chande Forecast Oscillator (CFO) calculates the percentage difference between
        the actual price and the Time Series Forecast (TSF), which is the endpoint of a
        linear regression line. It helps identify potential price reversals when the
        price deviates significantly from its forecasted value.

Formula:
    1. TSF = Linear regression line endpoint for each window
        2. CFO = scalar * (close - TSF) / close
        Interpretation:
        - Positive values: Current price above forecasted value (potential overbought)
        - Negative values: Current price below forecasted value (potential oversold)
        - Larger absolute values: Greater deviation from forecast

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.chande_forecast_oscillator. See Description
    and More info for background and references.

Availability:
    Default reference input, before filling or shifting: 8 leading missing rows.

Interpretation:
    Track changes in CFO_9 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 9.
    - scalar (float): Scale factor applied to the calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CFO_9``.

Column meaning + practical usage:
    CFO_9:
        Track changes in CFO_9 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['CFO_9'] = bta.chande_forecast_oscillator(df['close'])

    # Method 2: Named result and custom column
    result = bta.chande_forecast_oscillator(df['close'])
    df['custom_chande_forecast_oscillator'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.chande_forecast_oscillator(df['close']).rename('chande_forecast_oscillator_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.chande_forecast_oscillator()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'CFO_9']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chande_forecast_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.fmlabs.com/reference/default.htm?url=ForecastOscillator.htm
"""


def test():
    """
    Test function for the chande_forecast_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the chande_forecast_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["chande_forecast_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
