"""Closed-bar yang zhang volatility."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def yang_zhang_volatility(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Combine overnight and open-to-close sample variances with mean Rogers-Satchell variance."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    if not core.validate(open_, high, low, close):
        return None
    open_ = core.clean(open_)
    high = core.clean(high)
    low = core.clean(low)
    close = core.clean(close)
    k = 0.34 / (1.34 + (length + 1) / (length - 1))
    overnight = core.log(open_ / close.shift()).rolling(length).var()
    day = core.log(close / open_).rolling(length).var()
    rs = core.rogers(high, low, open_, close).rolling(length).mean()
    result = np.sqrt((overnight + k * day + (1 - k) * rs).clip(lower=0))
    offset = get_offset(offset)
    result = core.output(result, open_.index, "yang_zhang_volatility", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


yang_zhang_volatility.__doc__ = """
Name:
    Yang-Zhang Volatility

Description:
    Combine overnight and open-to-close sample variances with mean Rogers-Satchell variance.

Sources:
    Yang and Zhang overnight, open-to-close and Rogers-Satchell variance combination.

Formula:
    k = 0.34 / (1.34 + (length + 1) / (length - 1))
    overnight = log(open_ / close.shift()).rolling(length).var()
    day = log(close / open_).rolling(length).var()
    rs = rogers(high, low, open_, close).rolling(length).mean()
    result = np.sqrt((overnight + k * day + (1 - k) * rs).clip(lower=0))

Availability:
    Requires 21 complete bars. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Per-bar volatility in fractional units. Supply valid positive OHLC.

Parameters:
    - open_ (pd.Series): Opening prices.
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing observations. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: yang_zhang_volatility on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    yang_zhang_volatility:
        Per-bar volatility in fractional units. Supply valid positive OHLC.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.yang_zhang_volatility(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.yang_zhang_volatility(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("yang_zhang_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(yang_zhang_volatility)


if __name__ == "__main__":
    test()
