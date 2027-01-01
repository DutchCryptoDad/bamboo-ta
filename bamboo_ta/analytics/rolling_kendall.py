"""Closed-bar rolling kendall."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_kendall(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Concordant minus discordant return pairs divided by the geometric mean of untied counts."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            benchmark,
        )
    ):
        return None
    if not core.validate(close, benchmark):
        return None
    close = core.clean(close)
    benchmark = core.clean(benchmark)
    a, b = core.ret(close), core.ret(benchmark)
    result = core.windows(a, length, core.kendall, b)
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_kendall", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_kendall.__doc__ = """
Name:
    Rolling Kendall

Description:
    Concordant minus discordant return pairs divided by the geometric mean of untied counts.

Sources:
    Sample dependence measures and single-factor regression definitions.

Formula:
    a, b = (ret(close), ret(benchmark))
    result = windows(a, length, kendall, b)

Availability:
    Requires 31 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Kendall tau-b measures signed rank dependence.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_kendall on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_kendall:
        Kendall tau-b measures signed rank dependence.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.rolling_kendall(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_kendall(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_kendall", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Align clocks before comparison. Missing data can alter the effective sample.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_kendall)


if __name__ == "__main__":
    test()
