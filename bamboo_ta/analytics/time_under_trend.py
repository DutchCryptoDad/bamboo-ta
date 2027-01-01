"""Closed-bar time under trend."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def time_under_trend(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Trailing fraction of bars closing below their own trailing price mean."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    mean = close.rolling(length).mean()
    result = core.flags(close < mean, mean).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "time_under_trend", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


time_under_trend.__doc__ = """
Name:
    Time Under Trend

Description:
    Trailing fraction of bars closing below their own trailing price mean.

Sources:
    Bamboo TA trailing variants of rescaled range, fluctuation, run and change statistics.

Formula:
    mean = close.rolling(length).mean()
    result = flags(close < mean, mean).rolling(length).mean()

Availability:
    Requires 39 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Read near one as persistent weakness.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: time_under_trend on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    time_under_trend:
        Read near one as persistent weakness.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.time_under_trend(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.time_under_trend(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("time_under_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use the statistic as evidence of a change, then test on unseen periods.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(time_under_trend)


if __name__ == "__main__":
    test()
