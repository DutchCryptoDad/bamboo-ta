"""Closed-bar roll spread estimate."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def roll_spread_estimate(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Roll spread estimate from negative lag-one sample covariance of price changes."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = 2 * np.sqrt((-close.diff().rolling(length).cov(close.diff().shift())).clip(lower=0))
    offset = get_offset(offset)
    result = core.output(result, close.index, "roll_spread_estimate", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


roll_spread_estimate.__doc__ = """
Name:
    Roll Spread Estimate

Description:
    Roll spread estimate from negative lag-one sample covariance of price changes.

Sources:
    Roll implicit spread from lagged price change covariance.

Formula:
    result = 2 * np.sqrt((-close.diff().rolling(length).cov(close.diff().shift())).clip(lower=0))

Availability:
    Requires 22 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Full spread in price units with zero floor.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: roll_spread_estimate on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    roll_spread_estimate:
        Full spread in price units with zero floor.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.roll_spread_estimate(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.roll_spread_estimate(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("roll_spread_estimate", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(roll_spread_estimate)


if __name__ == "__main__":
    test()
