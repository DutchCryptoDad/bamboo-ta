"""Closed-bar return reversal score."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def return_reversal_score(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Negative z-score of current simple return using trailing sample deviation."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = -core.distance(r, length)
    offset = get_offset(offset)
    result = core.output(result, close.index, "return_reversal_score", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


return_reversal_score.__doc__ = """
Name:
    Return Reversal Score

Description:
    Negative z-score of current simple return using trailing sample deviation.

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = -distance(r, length)

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive when the latest return is unusually low.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: return_reversal_score on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    return_reversal_score:
        Positive when the latest return is unusually low.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.return_reversal_score(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.return_reversal_score(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("return_reversal_score", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(return_reversal_score)


if __name__ == "__main__":
    test()
