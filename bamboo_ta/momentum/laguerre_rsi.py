"""Bamboo TA calculations for laguerre rsi."""

# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill


def laguerre_rsi(
    close: pd.Series,
    length: int = 14,
    gamma: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Laguerre RSI (LRSI)."""
    length = int(length) if length and length > 0 else 14
    gamma = float(gamma) if gamma and 0 < gamma < 1 else 0.5
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    close_arr = close.values
    n = len(close)

    l0 = close_arr.copy()
    l1 = close_arr.copy()
    l2 = close_arr.copy()
    l3 = close_arr.copy()

    for i in range(1, n):
        l0[i] = (1 - gamma) * close_arr[i] + gamma * l0[i - 1]
        l1[i] = -gamma * l0[i] + l0[i - 1] + gamma * l1[i - 1]
        l2[i] = -gamma * l1[i] + l1[i - 1] + gamma * l2[i - 1]
        l3[i] = -gamma * l2[i] + l2[i - 1] + gamma * l3[i - 1]

    cu = np.zeros(n)
    cd = np.zeros(n)

    cu += np.maximum(l0 - l1, 0)
    cd += np.maximum(l1 - l0, 0)
    cu += np.maximum(l1 - l2, 0)
    cd += np.maximum(l2 - l1, 0)
    cu += np.maximum(l2 - l3, 0)
    cd += np.maximum(l3 - l2, 0)

    denominator = cu + cd
    denominator = np.where(denominator == 0, 1, denominator)
    lrsi = pd.Series(100 * cu / denominator, index=close.index)

    lrsi.name = f"{prefix}LRSI_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(lrsi, offset=offset, fillna=fill_value)


laguerre_rsi.__doc__ = """
Name:
    Laguerre RSI (LRSI)

Description:
    The Laguerre RSI is a modified RSI indicator that uses Laguerre
        polynomials to reduce lag and provide earlier signals. It adapts
        to price changes more quickly than the standard RSI while
        maintaining smooth oscillations.

        https://www.tradingview.com/script/3p0QrN5C-Laguerre-RSI/
        https://www.mesasoftware.com/papers/LaguerreFilters.pdf

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.laguerre_rsi. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    gamma = float(gamma) if gamma and 0 < gamma < 1 else 0.5
    l0[i] = (1 - gamma) * close_arr[i] + gamma * l0[i - 1]
    l1[i] = -gamma * l0[i] + l0[i - 1] + gamma * l1[i - 1]
    l2[i] = -gamma * l1[i] + l1[i - 1] + gamma * l2[i - 1]
    l3[i] = -gamma * l2[i] + l2[i - 1] + gamma * l3[i - 1]
    denominator = cu + cd
    denominator = np.where(denominator == 0, 1, denominator)
    lrsi = pd.Series(100 * cu / denominator, index=close.index)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in LRSI_14 between valid observations. Preserve missing values when
    comparing successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - gamma (float): Used in 1 - gamma. Default is 0.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``LRSI_14``.

Column meaning + practical usage:
    LRSI_14:
        Track changes in LRSI_14 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['LRSI_14'] = bta.laguerre_rsi(df['close'])

    # Method 2: Named result and custom column
    result = bta.laguerre_rsi(df['close'])
    df['custom_laguerre_rsi'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.laguerre_rsi(df['close']).rename('laguerre_rsi_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.laguerre_rsi()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'LRSI_14']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("laguerre_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/3p0QrN5C-Laguerre-RSI/
    https://www.mesasoftware.com/papers/LaguerreFilters.pdf
"""


def test():
    """
    Test function for the laguerre_rsi indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["laguerre_rsi"])


if __name__ == "__main__":
    test()
