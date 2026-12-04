# -*- coding: utf-8 -*-
# chande_forecast_oscillator.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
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
    tsf = pd.Series(index=close.index, dtype=float)

    for i in range(length - 1, len(close)):
        y = close.iloc[i-(length-1):i+1].values
        x = np.arange(length)

        # Calculate slope and intercept using linear regression
        slope, intercept = np.polyfit(x, y, 1)

        # Calculate forecast (regression line endpoint)
        forecast = intercept + slope * (length - 1)

        tsf.iloc[i] = forecast

    # Calculate CFO: percentage difference between actual and forecast
    result = scalar * (close - tsf) / close

    # Apply offset
    if offset != 0:
        result = result.shift(offset)

    # Fill NaN values
    if fillna is not None:
        result = result.fillna(fillna)

    # Name result with parameters
    name = f"CFO_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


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

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 9.
    - scalar (float): Controls the scalar calculation. Default is 100.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``CFO_9``.

Column meaning + practical usage:
    CFO_9:
        Output component; interpret its level or state using the Description and Formula above.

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
        test_indicator(globals()['chande_forecast_oscillator'])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")

# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
