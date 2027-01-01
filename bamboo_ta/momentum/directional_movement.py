"""Bamboo TA calculations for directional movement."""

# -*- coding: utf-8 -*-
# directional_movement.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import verify_series, get_offset, finalize_dataframe


def directional_movement(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    mamode: str = "rma",
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Directional Movement (DM)."""
    # Validate inputs
    min_period = length + drift
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    offset = get_offset(offset)

    if high is None or low is None:
        return None

    # Calculate up and down movements
    up = high - high.shift(drift)
    dn = low.shift(drift) - low

    # Calculate positive and negative directional movement
    # +DM: up movement when up > down and up > 0
    # -DM: down movement when down > up and down > 0
    pos_ = ((up > dn) & (up > 0)) * up
    neg_ = ((dn > up) & (dn > 0)) * dn

    # Replace zeros with NaN to avoid affecting the moving average
    pos_ = pos_.replace(0, np.nan)
    neg_ = neg_.replace(0, np.nan)

    # Calculate the moving average based on the selected mode
    if mamode.lower() == "rma":
        # RMA (Wilder's Smoothing Method)
        alpha = 1 / length
        pos = pos_.fillna(0).ewm(alpha=alpha, adjust=False).mean()
        neg = neg_.fillna(0).ewm(alpha=alpha, adjust=False).mean()
    elif mamode.lower() == "sma":
        pos = pos_.fillna(0).rolling(window=length).mean()
        neg = neg_.fillna(0).rolling(window=length).mean()
    elif mamode.lower() == "ema":
        pos = pos_.fillna(0).ewm(span=length, adjust=False).mean()
        neg = neg_.fillna(0).ewm(span=length, adjust=False).mean()
    else:
        raise ValueError("mamode must be one of 'rma', 'sma', or 'ema'")

    # Create result DataFrame with parameter-inclusive names
    columns = {f"DMP_{length}": pos, f"DMN_{length}": neg}

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


directional_movement.__doc__ = """
Name:
    Directional Movement (DM)

Description:
    The Directional Movement (DM) indicator was developed by J. Welles Wilder to
        determine which direction the price of an asset is moving. It compares prior
        highs and lows to yield two series: +DM (positive directional movement) and
        -DM (negative directional movement).

Formula:
    Up_Move = High - High[drift]
        Down_Move = Low[drift] - Low
        +DM = Up_Move if (Up_Move > Down_Move AND Up_Move > 0) else 0
        -DM = Down_Move if (Down_Move > Up_Move AND Down_Move > 0) else 0
        Then apply smoothing (RMA, SMA, or EMA) to both +DM and -DM series.
        Interpretation:
        - +DM (DMP): Measures upward price momentum
        - -DM (DMN): Measures downward price momentum
        - Higher +DM relative to -DM: Strong upward trend
        - Higher -DM relative to +DM: Strong downward trend
        - These values are components for DMI and ADX calculations
        The default RMA (Wilder's smoothing) method provides the most stable signals.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.directional_movement. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 0
    (DMP_14, DMN_14).

Interpretation:
    Read DMP_14 alongside DMN_14 on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - length (int): Primary lookback length. Default is 14.
    - mamode (str): Moving average method used for smoothing. Default is 'rma'.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``DMP_14``, ``DMN_14``.

Column meaning + practical usage:
    DMP_14:
        Positive directional movement component. Compare with DMN.
    DMN_14:
        Negative directional movement component. Compare with DMP.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['DMP_14', 'DMN_14']
    df[columns] = bta.directional_movement(df['high'], df['low'])

    # Method 2: Named result and individual column access
    result = bta.directional_movement(df['high'], df['low'])
    df['custom_DMP_14'] = result['DMP_14']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.directional_movement(df['high'], df['low']).add_prefix('directional_movement_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.directional_movement()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'DMP_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_movement", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/d/directionalmovement.asp
"""


def test():
    """
    Test function for the directional_movement indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the directional_movement indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["directional_movement"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
