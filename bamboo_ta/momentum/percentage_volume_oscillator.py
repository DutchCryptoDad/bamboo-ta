"""Bamboo TA calculations for percentage volume oscillator."""

# -*- coding: utf-8 -*-
# percentage_volume_oscillator.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    finalize_dataframe,
)


def percentage_volume_oscillator(
    volume: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Percentage Volume Oscillator (PVO)."""
    # Validate inputs (use slow as minimum period)
    min_period = max(fast, slow, signal)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if volume is None:
        return None

    # Calculate fast and slow EMAs using shared utility
    ema_fast = calculate_ema(volume, span=fast)
    ema_slow = calculate_ema(volume, span=slow)

    # Calculate PVO (percentage difference)
    pvo_line = ((ema_fast - ema_slow) / ema_slow) * 100

    # Calculate signal line (EMA of PVO)
    signal_line = calculate_ema(pvo_line, span=signal)

    # Calculate histogram
    histogram = pvo_line - signal_line

    # Create result DataFrame with parameter-inclusive names
    result = pd.DataFrame(
        {
            f"PVO_{fast}_{slow}_{signal}": pvo_line,
            f"PVOs_{fast}_{slow}_{signal}": signal_line,
            f"PVOh_{fast}_{slow}_{signal}": histogram,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


percentage_volume_oscillator.__doc__ = """
Name:
    Percentage Volume Oscillator (PVO)

Description:
    The Percentage Volume Oscillator (PVO) is a momentum oscillator for volume that
            measures the difference between two EMAs of volume as a percentage of the slow EMA.
            It's the volume equivalent of the PPO (Percentage Price Oscillator).

Formula:
    PVO = ((Fast EMA Volume - Slow EMA Volume) / Slow EMA Volume) * 100
            Signal = EMA(PVO, signal_period)
            Histogram = PVO - Signal
            The PVO helps identify:
            - Volume trends: Positive values indicate increasing volume, negative indicate decreasing
            - Volume momentum: Larger absolute values indicate stronger volume changes
            - Potential price moves: Volume often precedes price movements

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.percentage_volume_oscillator. See
    Description and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (PVO_12_26_9, PVOs_12_26_9, PVOh_12_26_9).

Interpretation:
    Read PVO_12_26_9 alongside PVOs_12_26_9 on the same row. The individual fields are
    described below.

Parameters:
    - volume (pandas.Series): Traded volume.
    - fast (int): Fast window in bars. Default is 12.
    - slow (int): Slow window in bars. Default is 26.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``PVO_12_26_9``, ``PVOs_12_26_9``, ``PVOh_12_26_9``.

Column meaning + practical usage:
    PVO_12_26_9:
        PVO (Percentage Volume Oscillator (PVO)). Access this field with result['PVO_12_26_9'].
    PVOs_12_26_9:
        PVOs (Percentage Volume Oscillator (PVO)). Access this field with
        result['PVOs_12_26_9'].
    PVOh_12_26_9:
        PVOh (Percentage Volume Oscillator (PVO)). Access this field with
        result['PVOh_12_26_9'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['PVO_12_26_9', 'PVOs_12_26_9', 'PVOh_12_26_9']
    df[columns] = bta.percentage_volume_oscillator(df['volume'])

    # Method 2: Named result and individual column access
    result = bta.percentage_volume_oscillator(df['volume'])
    df['custom_PVO_12_26_9'] = result['PVO_12_26_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.percentage_volume_oscillator(df['volume']).add_prefix('percentage_volume_oscillator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'PVO_12_26_9']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.percentage_volume_oscillator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("percentage_volume_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/p/pvo.asp
            https://www.tradingview.com/script/DdT7MmPa/
"""


def test():
    """
    Test function for the percentage_volume_oscillator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the percentage_volume_oscillator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["percentage_volume_oscillator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
