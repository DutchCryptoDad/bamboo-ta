"""Bamboo TA calculations for log return."""

# -*- coding: utf-8 -*-
# log_return.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    apply_offset_and_fill,
    resolve_fillna,
)


def log_return(
    close: pd.Series,
    length: int = 1,
    cumulative: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Log Return."""
    min_period = 2 if cumulative else max(length, 1) + 1
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if close is None:
        return None

    if cumulative:
        base = close.iloc[0]
        result = np.log(close / base)
    else:
        shifted = close.shift(length)
        result = np.log(close / shifted)

    name = "cum_log_return" if cumulative else "log_return"
    if prefix:
        name = f"{prefix}_{name}"
    result.name = name

    fill_value = resolve_fillna(fillna, numeric_default=0.0)
    result = apply_offset_and_fill(result, offset=offset, fillna=fill_value)
    return result


log_return.__doc__ = """
Name:
    Log Return

Description:
    Computes logarithmic returns for a price series. With ``cumulative=False`` the
        function calculates period-over-period returns: ln(Pt / Pt-length). With
        ``cumulative=True`` it measures the compounded return versus the first observation.

Sources:
    Bamboo TA implementation in bamboo_ta.utility.log_return. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = 2 if cumulative else max(length, 1) + 1
    shifted = close.shift(length)
    fill_value = resolve_fillna(fillna, numeric_default=0.0)

Availability:
    Default reference input, before filling or shifting: 1 leading missing rows.

Interpretation:
    Track changes in log_return between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 1.
    - cumulative (bool): Enable the cumulative option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``log_return``.

Column meaning + practical usage:
    log_return:
        Track changes in log_return between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['log_return'] = bta.log_return(df['close'])

    # Method 2: Named result and custom column
    result = bta.log_return(df['close'])
    df['custom_log_return'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.log_return(df['close']).rename('log_return_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.log_return()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'log_return']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("log_return", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for log_return."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["log_return"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
