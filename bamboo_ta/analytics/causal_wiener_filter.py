"""Closed-bar causal wiener filter."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def causal_wiener_filter(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Local Wiener shrinkage estimating noise by half the variance of differences."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    avg = close.rolling(length).mean()
    var = close.rolling(length).var()
    noise = close.diff().rolling(length).var() / 2
    gain = core.ratio((var - noise).clip(lower=0), var).where(var != 0, 0)
    result = avg + gain * (close - avg)
    offset = get_offset(offset)
    result = core.output(result, close.index, "causal_wiener_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


causal_wiener_filter.__doc__ = """
Name:
    Causal Wiener Filter

Description:
    Local Wiener shrinkage estimating noise by half the variance of differences.

Sources:
    Discrete-time causal filtering and state-space recursions.

Formula:
    avg = close.rolling(length).mean()
    var = close.rolling(length).var()
    noise = close.diff().rolling(length).var() / 2
    gain = ratio((var - noise).clip(lower=0), var).where(var != 0, 0)
    result = avg + gain * (close - avg)

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Near the mean when noise dominates.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: causal_wiener_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    causal_wiener_filter:
        Near the mean when noise dominates.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.causal_wiener_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.causal_wiener_filter(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("causal_wiener_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(causal_wiener_filter)


if __name__ == "__main__":
    test()
