"""Closed-bar kyle lambda proxy."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def kyle_lambda_proxy(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Slope of price changes on volume signed by close direction, including an intercept."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            volume,
        )
    ):
        return None
    if not core.validate(close, volume):
        return None
    close = core.clean(close)
    volume = core.clean(volume)
    result = core.windows(
        close.diff(), length, lambda a, b: core.ols(a, b)[0], np.sign(close.diff()) * volume
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "kyle_lambda_proxy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


kyle_lambda_proxy.__doc__ = """
Name:
    Kyle Lambda Proxy

Description:
    Slope of price changes on volume signed by close direction, including an intercept.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = windows(close.diff(), length, lambda a, b: ols(a, b)[0], np.sign(close.diff()) * volume)

Availability:
    Requires 21 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Estimated price movement per signed unit.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: kyle_lambda_proxy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    kyle_lambda_proxy:
        Estimated price movement per signed unit.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.kyle_lambda_proxy(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.kyle_lambda_proxy(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("kyle_lambda_proxy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(kyle_lambda_proxy)


if __name__ == "__main__":
    test()
