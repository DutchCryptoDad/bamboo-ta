"""Closed-bar ehlers roofing filter."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def ehlers_roofing_filter(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Ehlers-style two-pole high pass at twice length followed by a two-pole super smoother at length."""
    length = core.count(length, 6)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.lowpass(close, length, "roof")
    offset = get_offset(offset)
    result = core.output(result, close.index, "ehlers_roofing_filter", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


ehlers_roofing_filter.__doc__ = """
Name:
    Ehlers Roofing Filter

Description:
    Ehlers-style two-pole high pass at twice length followed by a two-pole super smoother at
    length.

Sources:
    Ehlers roofing filter architecture with a two-to-one ratio of filter periods.

Formula:
    result = lowpass(close, length, 'roof')

Availability:
    Steady-state initialization at first finite input and after gaps. Read at the current
    close. Undefined ratios remain missing before optional filling.

Interpretation:
    Oscillation around zero.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Smoothing span or filter period in bars. Minimum 6. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: ehlers_roofing_filter on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    ehlers_roofing_filter:
        Oscillation around zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.ehlers_roofing_filter(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.ehlers_roofing_filter(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ehlers_roofing_filter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Initialization matters. Preserve identical input history for replay.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ehlers_roofing_filter)


if __name__ == "__main__":
    test()
