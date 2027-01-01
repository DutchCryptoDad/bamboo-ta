"""Closed-bar regime dwell time."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def regime_dwell_time(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Count successive bars on the same side of the trailing mean."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.duration(np.sign(close - close.rolling(length).mean()))
    offset = get_offset(offset)
    result = core.output(result, close.index, "regime_dwell_time", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


regime_dwell_time.__doc__ = """
Name:
    Regime Dwell Time

Description:
    Count successive bars on the same side of the trailing mean.

Sources:
    Bamboo TA trailing variants of rescaled range, fluctuation, run and change statistics.

Formula:
    result = duration(np.sign(close - close.rolling(length).mean()))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    The first bar of a new side has duration one. Exact ties form their own state.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: regime_dwell_time on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    regime_dwell_time:
        The first bar of a new side has duration one. Exact ties form their own state.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.regime_dwell_time(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.regime_dwell_time(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("regime_dwell_time", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(regime_dwell_time)


if __name__ == "__main__":
    test()
