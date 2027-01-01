"""Closed-bar event anchored vwap."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def event_anchored_vwap(
    close: pd.Series,
    volume: pd.Series,
    anchor: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Accumulate volume-weighted closes starting at the specified event row."""
    anchor = core.count(anchor, 1)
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
    if anchor < 1:
        raise ValueError("Anchor is a one-based row")
    v = volume.where((np.arange(len(close)) >= anchor - 1) & close.notna() & (volume >= 0))
    result = core.ratio((close * v).cumsum(), v.cumsum())
    offset = get_offset(offset)
    result = core.output(result, close.index, "event_anchored_vwap", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


event_anchored_vwap.__doc__ = """
Name:
    Event-Anchored VWAP

Description:
    Accumulate volume-weighted closes starting at the specified event row.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    if anchor < 1:
        raise ValueError('Anchor is a one-based row')
    v = volume.where((np.arange(len(close)) >= anchor - 1) & close.notna() & (volume >= 0))
    result = ratio((close * v).cumsum(), v.cumsum())

Availability:
    At the first positive volume on or after the one-based anchor. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Benchmark subsequent closes against the average paid since an observed event.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - anchor (int): First observed event row, counting from one. Default is 1.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: event_anchored_vwap on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    event_anchored_vwap:
        Benchmark subsequent closes against the average paid since an observed event.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.event_anchored_vwap(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.event_anchored_vwap(anchor=2, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("event_anchored_vwap", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(event_anchored_vwap)


if __name__ == "__main__":
    test()
