"""Closed-bar rogers satchell volatility."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rogers_satchell_volatility(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Root mean Rogers-Satchell range term log(H/O)log(H/C) + log(L/O)log(L/C)."""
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
    result = np.sqrt(core.rogers(high, low, open_, close).rolling(length).mean().clip(lower=0))
    offset = get_offset(offset)
    result = core.output(result, open_.index, "rogers_satchell_volatility", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rogers_satchell_volatility.__doc__ = """
Name:
    Rogers-Satchell Volatility

Description:
    Root mean Rogers-Satchell range term log(H/O)log(H/C) + log(L/O)log(L/C).

Sources:
    Rogers and Satchell high-low-open-close variance estimator.

Formula:
    result = np.sqrt(rogers(high, low, open_, close).rolling(length).mean().clip(lower=0))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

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
    pd.Series: rogers_satchell_volatility on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rogers_satchell_volatility:
        Per-bar volatility in fractional units. Supply valid positive OHLC.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.rogers_satchell_volatility(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.rogers_satchell_volatility(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rogers_satchell_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rogers_satchell_volatility)


if __name__ == "__main__":
    test()
