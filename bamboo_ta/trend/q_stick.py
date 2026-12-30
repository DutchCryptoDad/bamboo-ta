"""Bamboo TA calculations for q stick."""

# -*- coding: utf-8 -*-
# q_stick.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)


def q_stick(
    open_: pd.Series,
    close: pd.Series,
    length: int = 10,
    ma_type: str = "SMA",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Q Stick Indicator."""
    length = max(int(length), 1)
    open_ = verify_series(open_, length)
    close = verify_series(close, length)
    offset = get_offset(offset)

    if open_ is None or close is None:
        return None

    diff = close - open_
    ma_type = (ma_type or "SMA").upper()

    if ma_type == "SMA":
        q_val = diff.rolling(window=length).mean()
    elif ma_type == "EMA":
        q_val = diff.ewm(span=length, adjust=False).mean()
    elif ma_type == "DEMA":
        ema1 = diff.ewm(span=length, adjust=False).mean()
        ema2 = ema1.ewm(span=length, adjust=False).mean()
        q_val = 2 * ema1 - ema2
    elif ma_type == "WMA":
        weights = np.arange(1, length + 1, dtype=float)
        q_val = diff.rolling(window=length).apply(
            lambda x: np.dot(x, weights[: len(x)]) / weights[: len(x)].sum(),
            raw=True,
        )
    elif ma_type == "HMA":
        half_length = max(int(length / 2), 1)
        sqrt_length = max(int(np.sqrt(length)), 1)

        def wma(series, window):
            weights = np.arange(1, window + 1, dtype=float)
            return series.rolling(window=window).apply(
                lambda x: np.dot(x, weights[: len(x)]) / weights[: len(x)].sum(),
                raw=True,
            )

        wma_half = wma(diff, half_length)
        wma_full = wma(diff, length)
        h_series = 2 * wma_half - wma_full
        q_val = wma(h_series, sqrt_length)
    elif ma_type == "RMA":
        alpha = 1.0 / length
        q_val = diff.ewm(alpha=alpha, adjust=False).mean()
    else:
        raise ValueError(f"Unsupported moving average type: {ma_type}")

    name = "q_stick"
    if prefix:
        name = f"{prefix}_{name}"
    q_val.name = name

    fill_value = resolve_fillna(fillna)
    q_val = apply_offset_and_fill(q_val, offset=offset, fillna=fill_value)
    return q_val


q_stick.__doc__ = """
Name:
    Q Stick Indicator

Description:
    Measures buying vs selling pressure by averaging the difference between close and open
        over a lookback using various moving-average options.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.q_stick. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    diff = close - open_
    ma_type = (ma_type or 'SMA').upper()
    q_val = diff.rolling(window=length).mean()
    q_val = diff.ewm(span=length, adjust=False).mean()
    ema1 = diff.ewm(span=length, adjust=False).mean()
    ema2 = ema1.ewm(span=length, adjust=False).mean()
    q_val = 2 * ema1 - ema2
    weights = np.arange(1, length + 1, dtype=float)

Availability:
    Default reference input, before filling or shifting: 9 leading missing rows.

Interpretation:
    Track changes in q_stick between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - open_ (pandas.Series): Opening prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 10.
    - ma_type (str): Type of moving average used for smoothing. Default is 'SMA'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``q_stick``.

Column meaning + practical usage:
    q_stick:
        Track changes in q_stick between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['q_stick'] = bta.q_stick(df['open'], df['close'])

    # Method 2: Named result and custom column
    result = bta.q_stick(df['open'], df['close'])
    df['custom_q_stick'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.q_stick(df['open'], df['close']).rename('q_stick_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.q_stick()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'q_stick']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("q_stick", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the q_stick indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["q_stick"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
