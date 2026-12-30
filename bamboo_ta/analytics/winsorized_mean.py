"""Closed-bar winsorized mean."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def winsorized_mean(
    close: pd.Series,
    length: int = 20,
    fraction: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Winsorize floor(length times fraction) values at each tail before taking the mean."""
    length = core.count(length, 2)
    core.number(fraction, "fraction", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    if fraction >= 0.5:
        raise ValueError("Trim fraction must be below half")
    k = int(length * fraction)
    result = core.windows(
        close,
        length,
        lambda a: np.sort(a, axis=1)[:, np.clip(np.arange(length), k, length - 1 - k)].mean(axis=1),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "winsorized_mean", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


winsorized_mean.__doc__ = """
Name:
    Winsorized Mean

Description:
    Winsorize floor(length times fraction) values at each tail before taking the mean.

Sources:
    Finite-sample robust statistics and empirical distribution definitions.

Formula:
    if fraction >= 0.5:
        raise ValueError('Trim fraction must be below half')
    k = int(length * fraction)
    result = windows(close, length, lambda a: np.sort(a, axis=1)[:, np.clip(np.arange(length), k, length - 1 - k)].mean(axis=1))

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Compare with the ordinary mean to assess sensitivity to extremes.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - fraction (float): Per-tail proportion above zero and below one half. Default is 0.1.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: winsorized_mean on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    winsorized_mean:
        Compare with the ordinary mean to assess sensitivity to extremes.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.winsorized_mean(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.winsorized_mean(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("winsorized_mean", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Window statistics weight observations equally unless specified.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(winsorized_mean)


if __name__ == "__main__":
    test()
