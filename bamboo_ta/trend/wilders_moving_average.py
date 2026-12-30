"""Bamboo TA calculations for wilders moving average."""

# -*- coding: utf-8 -*-
# wilders_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_rma,
    apply_offset_and_fill,
    resolve_fillna,
)


def wilders_moving_average(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Wilder's Moving Average (RMA)."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    result = calculate_rma(close, length=length)

    # Generate column name with parameters
    name = f"RMA_{length}"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    # Apply post-processing
    fill_value = resolve_fillna(fillna)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)

    return result


wilders_moving_average.__doc__ = """
Name:
    Wilder's Moving Average (RMA)

Description:
    Wilder's Moving Average (RMA), also known as Smoothed Moving Average (SMMA)
        or Wilder's Smoothing, is a type of exponential moving average developed by
        J. Welles Wilder Jr. for use in his technical indicators (RSI, ATR, ADX).
        The RMA applies less weight to recent prices compared to standard EMA, resulting
        in a smoother line that is less responsive to short-term price fluctuations.

Formula:
    alpha = 1 / length
        RMA[0] = first observed value
        RMA[t] = alpha × Price[t] + (1 - alpha) × RMA[t-1]
        This is equivalent to an EMA with alpha = 1/length, or span = 2×length - 1.
        The recursive calculation starts at the first observation. Outputs
        are hidden until length valid observations exist. This differs from
        initializing with a simple average. Both adjusted and recursive
        exponential weighting use only current and past observations.
        Interpretation:
        - Trend Identification: Price above RMA suggests uptrend, below suggests downtrend
        - Smoothness: RMA is smoother than EMA with same period, slower to respond
        - Support/Resistance: Acts as dynamic support/resistance like other moving averages
        - Component Indicator: Foundation for RSI, ATR, ADX calculations

Sources:
    Bamboo TA implementation in bamboo_ta.trend.wilders_moving_average. See Description and
    More info for background and references.

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in RMA_10 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``RMA_10``.

Column meaning + practical usage:
    RMA_10:
        Track changes in RMA_10 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['RMA_10'] = bta.wilders_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.wilders_moving_average(df['close'])
    df['custom_wilders_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.wilders_moving_average(df['close']).rename('wilders_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.wilders_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'RMA_10']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wilders_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    J. Welles Wilder Jr., "New Concepts in Technical Trading Systems" (1978)
"""


def test():
    """Test function for the wilders_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["wilders_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
