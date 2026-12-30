"""Closed-bar hour of week volatility."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def hour_of_week_volatility(
    close: pd.Series,
    length: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Estimate the historical sample return deviation for this hour of the week from preceding matching bars."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    core.calendar(close)
    index = close.index
    result = core.slot(core.ret(close), index.day_of_week * 24 + index.hour, length, "std")
    offset = get_offset(offset)
    result = core.output(result, close.index, "hour_of_week_volatility", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


hour_of_week_volatility.__doc__ = """
Name:
    Hour Of Week Volatility

Description:
    Estimate the historical sample return deviation for this hour of the week from preceding
    matching bars.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    calendar(close)
    index = close.index
    result = slot(ret(close), index.day_of_week * 24 + index.hour, length, 'std')

Availability:
    Requires four prior valid returns with the same calendar key. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Return units per input bar. Intraday rows count as separate observations.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Prior matching observations. Minimum 2. Default is 4.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: hour_of_week_volatility on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    hour_of_week_volatility:
        Return units per input bar. Intraday rows count as separate observations.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.hour_of_week_volatility(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.hour_of_week_volatility(length=6, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hour_of_week_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hour_of_week_volatility)


if __name__ == "__main__":
    test()
