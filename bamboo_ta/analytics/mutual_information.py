"""Closed-bar mutual information."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def mutual_information(
    close: pd.Series,
    length: int = 32,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Empirical mutual information in nats between adjacent above-median flags."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, core.information)
    offset = get_offset(offset)
    result = core.output(result, close.index, "mutual_information", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


mutual_information.__doc__ = """
Name:
    Mutual Information

Description:
    Empirical mutual information in nats between adjacent above-median flags.

Sources:
    Discrete spectral analysis and finite-sample information measures.

Formula:
    Use binary flags x = price above window median. Return H(x[:-1]) + H(x[1:]) - H(paired
    flags), where H is empirical Shannon entropy in nats.

Availability:
    The first complete window ends at bar 32 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Captures dependence in the binary state, including alternation.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 32.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: mutual_information on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    mutual_information:
        Captures dependence in the binary state, including alternation.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.mutual_information(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.mutual_information(length=34, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("mutual_information", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Short windows can exhibit spurious structure. Compare with surrogate series.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mutual_information)


if __name__ == "__main__":
    test()
