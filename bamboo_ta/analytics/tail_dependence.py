"""Closed-bar tail dependence."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def tail_dependence(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    quantile: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Empirical probability of an asset lower-tail return conditional on benchmark lower-tail returns at linear sample quantiles."""
    length = core.count(length, 2)
    core.number(quantile, "quantile", True)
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
    result = core.windows(
        a,
        length,
        lambda x, y: (
            np.mean(
                (x <= np.quantile(x, quantile, axis=1)[:, None])
                & (y <= np.quantile(y, quantile, axis=1)[:, None]),
                axis=1,
            )
            / np.mean(y <= np.quantile(y, quantile, axis=1)[:, None], axis=1)
        ),
        b,
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "tail_dependence", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


tail_dependence.__doc__ = """
Name:
    Tail Dependence

Description:
    Empirical probability of an asset lower-tail return conditional on benchmark lower-tail
    returns at linear sample quantiles.

Sources:
    Sample dependence measures and single-factor regression definitions.

Formula:
    a, b = (ret(close), ret(benchmark))
    result = windows(a, length, lambda x, y: np.mean((x <= np.quantile(x, quantile, axis=1)[:, None]) & (y <= np.quantile(y, quantile, axis=1)[:, None]), axis=1) / np.mean(y <= np.quantile(y, quantile, axis=1)[:, None], axis=1), b)

Availability:
    Requires 31 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Finite-threshold dependence including all ties, not an asymptotic coefficient.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - quantile (float): Lower tail fraction between zero and one. Default is 0.1.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: tail_dependence on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    tail_dependence:
        Finite-threshold dependence including all ties, not an asymptotic coefficient.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.tail_dependence(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.tail_dependence(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("tail_dependence", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Align clocks before comparison. Missing data can alter the effective sample.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(tail_dependence)


if __name__ == "__main__":
    test()
