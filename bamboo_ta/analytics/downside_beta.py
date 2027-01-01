"""Closed-bar downside beta."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def downside_beta(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Return regression slope only on negative benchmark bars with intercept."""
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
    result = core.windows(a, length, lambda x, y: core.conditional_beta(x, y, False), b)
    offset = get_offset(offset)
    result = core.output(result, close.index, "downside_beta", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


downside_beta.__doc__ = """
Name:
    Downside Beta

Description:
    Return regression slope only on negative benchmark bars with intercept.

Sources:
    Sample dependence measures and single-factor regression definitions.

Formula:
    a, b = (ret(close), ret(benchmark))
    result = windows(a, length, lambda x, y: conditional_beta(x, y, False), b)

Availability:
    Requires 31 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Measures downside sensitivity when at least two benchmark declines differ.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: downside_beta on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    downside_beta:
        Measures downside sensitivity when at least two benchmark declines differ.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.downside_beta(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.downside_beta(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("downside_beta", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Align clocks before comparison. Missing data can alter the effective sample.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(downside_beta)


if __name__ == "__main__":
    test()
