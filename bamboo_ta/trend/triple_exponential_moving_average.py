"""Bamboo TA calculations for triple exponential moving average."""

# -*- coding: utf-8 -*-
# triple_exponential_moving_average.py
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    calculate_ema,
    apply_offset_and_fill,
    resolve_fillna,
)


def triple_exponential_moving_average(
    close: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Triple Exponential Moving Average."""
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    ema1 = calculate_ema(close, span=length)
    ema2 = calculate_ema(ema1, span=length)
    ema3 = calculate_ema(ema2, span=length)
    tema = 3 * (ema1 - ema2) + ema3

    name = "tema"
    if prefix:
        name = f"{prefix}_{name}"
    tema.name = name

    fill_value = resolve_fillna(fillna)
    tema = apply_offset_and_fill(tema, offset=offset, fillna=fill_value)
    return tema


triple_exponential_moving_average.__doc__ = """
Name:
    Triple Exponential Moving Average

Description:
    Triple Exponential Moving Average (TEMA)

Sources:
    Bamboo TA implementation in bamboo_ta.trend.triple_exponential_moving_average. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    ema1 = calculate_ema(close, span=length)
    ema2 = calculate_ema(ema1, span=length)
    ema3 = calculate_ema(ema2, span=length)
    tema = 3 * (ema1 - ema2) + ema3
    fill_value = resolve_fillna(fillna)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in tema between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``tema``.

Column meaning + practical usage:
    tema:
        Track changes in tema between valid observations. Preserve missing values when comparing
        successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['tema'] = bta.triple_exponential_moving_average(df['close'])

    # Method 2: Named result and custom column
    result = bta.triple_exponential_moving_average(df['close'])
    df['custom_triple_exponential_moving_average'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.triple_exponential_moving_average(df['close']).rename('triple_exponential_moving_average_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.triple_exponential_moving_average()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'tema']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_exponential_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the triple_exponential_moving_average indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["triple_exponential_moving_average"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
