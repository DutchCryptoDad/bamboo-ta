"""Closed-bar har volatility forecast."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def har_volatility_forecast(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Equal-weight HAR-style forecast using current, five-bar and long-window mean squared log returns."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r2 = core.log(close).diff() ** 2
    result = np.sqrt((r2 + r2.rolling(5).mean() + r2.rolling(length).mean()) / 3)
    offset = get_offset(offset)
    result = core.output(result, close.index, "har_volatility_forecast", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


har_volatility_forecast.__doc__ = """
Name:
    HAR Volatility Forecast

Description:
    Equal-weight HAR-style forecast using current, five-bar and long-window mean squared log
    returns.

Sources:
    Heterogeneous autoregressive volatility model with fixed equal weights, inspired by Corsi.

Formula:
    r2 = log(close).diff() ** 2
    result = np.sqrt((r2 + r2.rolling(5).mean() + r2.rolling(length).mean()) / 3)

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Next-bar risk estimate at the forecast origin, with fixed coefficients.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: har_volatility_forecast on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    har_volatility_forecast:
        Next-bar risk estimate at the forecast origin, with fixed coefficients.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.har_volatility_forecast(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.har_volatility_forecast(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("har_volatility_forecast", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(har_volatility_forecast)


if __name__ == "__main__":
    test()
