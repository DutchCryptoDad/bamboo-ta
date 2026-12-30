"""Closed-bar directional change events."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def directional_change_events(
    close: pd.Series,
    threshold: float = 0.03,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Confirm reversals from running highs and lows at a specified percentage."""
    core.number(threshold, "threshold", True)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.change(close, threshold, "event")
    offset = get_offset(offset)
    result = core.output(result, close.index, "directional_change_events", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


directional_change_events.__doc__ = """
Name:
    Directional Change Events

Description:
    Confirm reversals from running highs and lows at a specified percentage.

Sources:
    Bamboo TA trailing variants of rescaled range, fluctuation, run and change statistics.

Formula:
    result = change(close, threshold, 'event')

Availability:
    Starts neutral at the first positive price and resets across gaps. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    One signals an upward reversal and minus one a downward reversal. Zero means neither.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - threshold (float): Fractional reversal size between zero and one. Default is 0.03.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: directional_change_events on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    directional_change_events:
        One signals an upward reversal and minus one a downward reversal. Zero means neither.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.directional_change_events(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.directional_change_events(threshold=0.027, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_change_events", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(directional_change_events)


if __name__ == "__main__":
    test()
