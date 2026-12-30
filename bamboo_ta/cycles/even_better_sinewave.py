"""Bamboo TA calculations for even better sinewave."""

# -*- coding: utf-8 -*-
# even_better_sinewave_NEW.py
# Series-based refactored version
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def even_better_sinewave(
    close: pd.Series,
    length: int = 40,
    bars: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Even Better SineWave (EBSW)."""
    # Validate arguments
    length = int(length) if length and length > 38 else 40
    bars = int(bars) if bars and bars > 0 else 10

    # Validate input
    close = verify_series(close, max(length, 2))
    offset = get_offset(offset)

    if close is None:
        return None

    # Initialize variables
    m = len(close)

    # Pre-allocate result array
    result = np.full(m, np.nan)

    # State variables for the calculation
    alpha1 = 0.0
    HP = 0.0
    lastClose = 0.0
    lastHP = 0.0
    FilterHist = [0.0, 0.0]  # Filter history (needs 2 values for moving window)

    # Calculate coefficient for high-pass filter
    alpha1_coeff = 360 / length * np.pi / 180
    alpha1 = (1 - np.sin(alpha1_coeff)) / np.cos(alpha1_coeff)

    # Calculate coefficients for super smoother filter
    a1 = np.exp(-np.sqrt(2) * np.pi / bars)
    b1 = 2 * a1 * np.cos(np.sqrt(2) * 180 / bars * np.pi / 180)
    c2 = b1
    c3 = -1 * a1 * a1
    c1 = 1 - c2 - c3

    # Start calculation from index length-1
    close_values = close.to_numpy()
    for i in range(length, m):
        # HighPass filter cyclic components whose periods are shorter than Duration input
        HP = 0.5 * (1 + alpha1) * (close_values[i] - lastClose) + alpha1 * lastHP

        # Smooth with a Super Smoother Filter from equation 3-3
        Filt = c1 * (HP + lastHP) / 2 + c2 * FilterHist[1] + c3 * FilterHist[0]

        # 3 Bar average of Wave amplitude and power
        Wave = (Filt + FilterHist[1] + FilterHist[0]) / 3.0
        Pwr = (Filt * Filt + FilterHist[1] * FilterHist[1] + FilterHist[0] * FilterHist[0]) / 3.0

        # Normalize the Average Wave to Square Root of the Average Power
        # Avoid division by zero
        if Pwr > 0:
            Wave = Wave / np.sqrt(Pwr)
        else:
            Wave = 0.0

        # Store result
        result[i] = Wave

        # Update state for next iteration
        FilterHist[0] = FilterHist[1]
        FilterHist[1] = Filt
        lastHP = HP
        lastClose = close_values[i]

    # Create series with result
    name = f"EBSW_{length}_{bars}"
    if prefix:
        name = f"{prefix}_{name}"

    result_series = pd.Series(result, index=close.index, name=name)

    fill_value = resolve_fillna(fillna)
    result_series = apply_offset_and_fill(result_series, offset=offset, fillna=fill_value)

    return result_series


even_better_sinewave.__doc__ = """
Name:
    Even Better SineWave (EBSW)

Description:
    The Even Better SineWave (EBSW) indicator, developed by John F. Ehlers,
        measures market cycles using a two-stage filtering approach: a high-pass
        filter removes trend and slow-moving components, and a Super Smoother
        filter reduces high-frequency noise. The filtered signal is then
        normalized by the square root of its own power, producing a bounded
        output between -1 and 1 that behaves like a smoothed sine wave aligned
        with the dominant market cycle.

        Key Features:
        - High-pass filter removes trend components with periods longer than `length`
        - Super Smoother filter removes noise shorter than `bars` period
        - Output is power-normalized, bounded between -1 and 1
        - Identifies cycle peaks (+1) and troughs (-1) cleanly
        - Minimum viable `length` is 39 due to filter stability requirements

Formula:
    alpha1 = (1 - sin(360/length * pi/180)) / cos(360/length * pi/180)
        HP[i]   = 0.5 * (1 + alpha1) * (close[i] - close[i-1]) + alpha1 * HP[i-1]
        Filt[i] = c1 * (HP[i] + HP[i-1]) / 2 + c2 * Filt[i-1] + c3 * Filt[i-2]
        Wave    = (Filt[i] + Filt[i-1] + Filt[i-2]) / 3
        Power   = (Filt[i]^2 + Filt[i-1]^2 + Filt[i-2]^2) / 3
        EBSW    = Wave / sqrt(Power)

        Super Smoother coefficients (bars period):
        a1 = exp(-sqrt(2) * pi / bars)
        b1 = 2 * a1 * cos(sqrt(2) * 180/bars * pi/180)
        c2 = b1,  c3 = -a1^2,  c1 = 1 - c2 - c3

Sources:
    Bamboo TA implementation in bamboo_ta.cycles.even_better_sinewave. See Description and
    More info for background and references.

Availability:
    Default reference input, before filling or shifting: 40 leading missing rows.

Interpretation:
    Track changes in EBSW_40_10 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 40.
    - bars (int): Used in bars > 0. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``EBSW_40_10``.

Column meaning + practical usage:
    EBSW_40_10:
        Track changes in EBSW_40_10 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['EBSW_40_10'] = bta.even_better_sinewave(df['close'])

    # Method 2: Named result and custom column
    result = bta.even_better_sinewave(df['close'])
    df['custom_even_better_sinewave'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.even_better_sinewave(df['close']).rename('even_better_sinewave_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.even_better_sinewave()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'EBSW_40_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("even_better_sinewave", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.prorealcode.com/prorealtime-indicators/even-better-sinewave/
        J.F.Ehlers 'Cycle Analytics for Traders', 2014
"""


def test():
    """
    Test function for the even_better_sinewave indicator.

    This function uses the generic test_indicator function from bamboo_ta
    to test the even_better_sinewave indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["even_better_sinewave"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
