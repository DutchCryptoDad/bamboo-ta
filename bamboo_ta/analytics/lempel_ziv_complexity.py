"""Closed-bar lempel ziv complexity."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def lempel_ziv_complexity(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """LZ78 phrase count on a binary above-median series, including a final unfinished phrase."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = close.rolling(length).apply(core.lz, raw=True)
    offset = get_offset(offset)
    result = core.output(result, close.index, "lempel_ziv_complexity", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


lempel_ziv_complexity.__doc__ = """
Name:
    Lempel-Ziv Complexity

Description:
    LZ78 phrase count on a binary above-median series, including a final unfinished phrase.

Sources:
    Lempel-Ziv 1978 incremental dictionary parsing.

Formula:
    result = close.rolling(length).apply(lz, raw=True)

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Compare only at equal window sizes.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: lempel_ziv_complexity on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    lempel_ziv_complexity:
        Compare only at equal window sizes.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.lempel_ziv_complexity(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.lempel_ziv_complexity(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("lempel_ziv_complexity", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(lempel_ziv_complexity)


if __name__ == "__main__":
    test()
