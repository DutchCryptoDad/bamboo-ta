"""Closed-bar rolling cosine similarity."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def rolling_cosine_similarity(
    close: pd.Series,
    benchmark: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Cosine of the angle between uncentered simple return vectors."""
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
    result = core.windows(
        a,
        length,
        lambda x, y: (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1)),
        b,
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "rolling_cosine_similarity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


rolling_cosine_similarity.__doc__ = """
Name:
    Rolling Cosine Similarity

Description:
    Cosine of the angle between uncentered simple return vectors.

Sources:
    Sample dependence measures and single-factor regression definitions.

Formula:
    a, b = (ret(close), ret(benchmark))
    result = windows(a, length, lambda x, y: (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1)), b)

Availability:
    Requires 31 prices by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Near one indicates alignment of return vectors.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - benchmark (pd.Series): Second aligned price series.
    - length (int): Trailing bars. Minimum 2. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: rolling_cosine_similarity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    rolling_cosine_similarity:
        Near one indicates alignment of return vectors.

Examples:
    import bamboo_ta as bta
    # Illustration only. Substitute the second asset's aligned closes.
    benchmark = df['open']

    # Method 1: Direct call
    value = bta.rolling_cosine_similarity(df['close'], benchmark)

    # Method 2: Customize the frame calculation
    alternate = df.bta.rolling_cosine_similarity(benchmark=benchmark, length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_cosine_similarity", benchmark=benchmark, alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Align clocks before comparison. Missing data can alter the effective sample.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_cosine_similarity)


if __name__ == "__main__":
    test()
