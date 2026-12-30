"""Closed-bar record high intensity."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def record_high_intensity(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fraction of the last n bars exceeding their own previous n-bar closing high."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    high = close.shift().rolling(length).max()
    result = core.flags(close > high, close + high).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "record_high_intensity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


record_high_intensity.__doc__ = """
Name:
    Record High Intensity

Description:
    Fraction of the last n bars exceeding their own previous n-bar closing high.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    high = close.shift().rolling(length).max()
    result = flags(close > high, close + high).rolling(length).mean()

Availability:
    Requires 40 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Repeated records indicate a sustained breakout.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: record_high_intensity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    record_high_intensity:
        Repeated records indicate a sustained breakout.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.record_high_intensity(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.record_high_intensity(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("record_high_intensity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(record_high_intensity)


if __name__ == "__main__":
    test()
