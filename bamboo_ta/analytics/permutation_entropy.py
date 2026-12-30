"""Closed-bar permutation entropy."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def permutation_entropy(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Normalized Shannon entropy of ordinal patterns of three closes with stable ties."""
    length = core.count(length, 3)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.permutation)
    offset = get_offset(offset)
    result = core.output(result, close.index, "permutation_entropy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


permutation_entropy.__doc__ = """
Name:
    Permutation Entropy

Description:
    Normalized Shannon entropy of ordinal patterns of three closes with stable ties.

Sources:
    Bandt and Pompe permutation entropy with embedding dimension three.

Formula:
    result = windows(close, length, permutation)

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Near zero indicates repeated local ordering.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 3. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: permutation_entropy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    permutation_entropy:
        Near zero indicates repeated local ordering.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.permutation_entropy(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.permutation_entropy(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("permutation_entropy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(permutation_entropy)


if __name__ == "__main__":
    test()
