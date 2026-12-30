"""Closed-bar session range percentile."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def session_range_percentile(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    quantile: float = 0.8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Ratio of current running session range to a selected percentile of completed daily ranges."""
    length = core.count(length, 2)
    core.number(quantile, "quantile", True)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
        )
    ):
        return None
    if not core.validate(high, low):
        return None
    high = core.clean(high)
    low = core.clean(low)
    day = core.calendar(high)
    width = high.groupby(day).cummax() - low.groupby(day).cummin()
    history = width.groupby(day).last().shift().rolling(length)
    levels = history.quantile(quantile).reindex(day)
    result = core.ratio(width, pd.Series(levels.to_numpy(), index=high.index))
    offset = get_offset(offset)
    result = core.output(result, high.index, "session_range_percentile", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


session_range_percentile.__doc__ = """
Name:
    Session Range Percentile

Description:
    Ratio of current running session range to a selected percentile of completed daily ranges.

Sources:
    Gregorian calendar session statistics in the timestamp index time zone.

Formula:
    day = calendar(high)
    width = high.groupby(day).cummax() - low.groupby(day).cummin()
    history = width.groupby(day).last().shift().rolling(length)
    levels = history.quantile(quantile).reindex(day)
    result = ratio(width, pd.Series(levels.to_numpy(), index=high.index))

Availability:
    After 20 complete observed sessions by default. Read at the current close. Undefined
    ratios remain missing before optional filling.

Interpretation:
    Above one means the selected historical percentile has been exceeded.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - length (int): Prior observed sessions. Minimum 2. Default is 20.
    - quantile (float): Historical percentile expressed as a fraction in (0,1). Default is 0.8.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: session_range_percentile on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    session_range_percentile:
        Above one means the selected historical percentile has been exceeded.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.session_range_percentile(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.session_range_percentile(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("session_range_percentile", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use an ordered DatetimeIndex. Days start at local midnight and absent days are skipped.
    Set the time zone before calling. Calendar holidays are not inferred.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(session_range_percentile)


if __name__ == "__main__":
    test()
