"""Bamboo TA calculations for super smoother filter."""

# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, resolve_fillna, apply_offset_and_fill


def super_smoother_filter(
    close: pd.Series,
    length: int = 20,
    poles: int = 2,
    everget: bool = False,
    pi: float = 3.14159,
    sqrt2: float = 1.414,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series:
    """Ehler's Super Smoother Filter (SSF)."""
    length = int(length) if length and length > 0 else 20
    poles = int(poles) if poles in [2, 3] else 2
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    m = close.size
    close_arr = close.values
    ssf_arr = np.copy(close_arr)

    if poles == 2:
        # Match pandas-ta default (Ehlers) or everget version
        if everget:
            # Everget version from TradingView
            # https://www.tradingview.com/script/VdJy0yBJ-Ehlers-Super-Smoother-Filter/
            arg = pi * sqrt2 / length
            a = np.exp(-arg)
            b = 2 * a * np.cos(arg)
            c = a * a - b + 1

            for i in range(2, m):
                if not np.isnan(close_arr[i]):
                    ssf_arr[i] = (
                        0.5 * c * (close_arr[i] + close_arr[i - 1])
                        + b * ssf_arr[i - 1]
                        - a * a * ssf_arr[i - 2]
                    )
        else:
            # Default Ehlers formula from traders.com
            # Uses cos(180 * ratio) not cos(pi * ratio)
            ratio = sqrt2 / length
            a = np.exp(-pi * ratio)
            b = 2 * a * np.cos(180 * ratio)  # Note: 180 not pi!
            c = a * a - b + 1

            for i in range(2, m):
                if not np.isnan(close_arr[i]):
                    ssf_arr[i] = (
                        0.5 * c * (close_arr[i] + close_arr[i - 1])
                        + b * ssf_arr[i - 1]
                        - a * a * ssf_arr[i - 2]
                    )

    elif poles == 3:
        # 3-pole version
        x = pi / length
        a0 = np.exp(-x)
        b0 = 2 * a0 * np.cos(np.sqrt(3) * x)
        c0 = a0 * a0

        c4 = c0 * c0
        c3 = -c0 * (1 + b0)
        c2 = c0 + b0
        c1 = 1 - c2 - c3 - c4

        for i in range(3, m):
            if not np.isnan(close_arr[i]):
                ssf_arr[i] = (
                    c1 * close_arr[i]
                    + c2 * ssf_arr[i - 1]
                    + c3 * ssf_arr[i - 2]
                    + c4 * ssf_arr[i - 3]
                )

    ssf = pd.Series(ssf_arr, index=close.index)
    ssf.name = f"{prefix}SSF{'e' if everget else ''}_{length}"

    fill_value = resolve_fillna(fillna)
    return apply_offset_and_fill(ssf, offset=offset, fillna=fill_value)


super_smoother_filter.__doc__ = """
Name:
    Ehler's Super Smoother Filter (SSF)

Description:
    John F. Ehlers's solution to reduce lag and remove aliasing noise
        with his research in aerospace analog filter design. This indicator
        comes with two versions determined by the keyword poles (2 or 3).
        Since SSF is a Recursive Digital Filter, the number of poles
        determines how many prior recursive SSF bars to include in the design.

        http://www.stockspotter.com/files/PredictiveIndicators.pdf
        http://traders.com/documentation/feedbk_docs/2014/01/traderstips.html

Sources:
    Bamboo TA implementation in bamboo_ta.trend.super_smoother_filter. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    poles = int(poles) if poles in [2, 3] else 2
    arg = pi * sqrt2 / length
    a = np.exp(-arg)
    b = 2 * a * np.cos(arg)
    c = a * a - b + 1
    ssf_arr[i] = 0.5 * c * (close_arr[i] + close_arr[i - 1]) + b * ssf_arr[i - 1] - a * a * ssf_arr[i - 2]
    ratio = sqrt2 / length
    a = np.exp(-pi * ratio)

Availability:
    Default reference input, before filling or shifting: 0 leading missing rows.

Interpretation:
    Track changes in SSF_20 between valid observations. Preserve missing values when comparing
    successive candles.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - poles (int): Used in poles == 2. Default is 2.
    - everget (bool): Enable the everget option when true. Default is False.
    - pi (float): Used in pi * sqrt2. Default is 3.14159.
    - sqrt2 (float): Used in pi * sqrt2. Default is 1.414.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.Series: Values named ``SSF_20``.

Column meaning + practical usage:
    SSF_20:
        Track changes in SSF_20 between valid observations. Preserve missing values when
        comparing successive candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct assignment
    df['SSF_20'] = bta.super_smoother_filter(df['close'])

    # Method 2: Named result and custom column
    result = bta.super_smoother_filter(df['close'])
    df['custom_super_smoother_filter'] = result
    print(result.tail())

    # Method 3: Index-aligned join
    joined = bta.super_smoother_filter(df['close']).rename('super_smoother_filter_joined')
    df = df.join(joined)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.super_smoother_filter()
    df[accessor_result.name] = accessor_result

    # Practical usage: align the indicator with price for analysis or plotting
    analysis = df[['close', 'SSF_20']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("super_smoother_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    http://www.stockspotter.com/files/PredictiveIndicators.pdf
    http://traders.com/documentation/feedbk_docs/2014/01/traderstips.html
"""


def test():
    """
    Test function for the super_smoother_filter indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["super_smoother_filter"])


if __name__ == "__main__":
    test()
