"""Closed-bar ou half life."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def ou_half_life(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """log(0.5)/log(phi) for a fitted autoregressive slope in (0,1)."""
    length = core.count(length, 4)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.windows(close, length, lambda a: core.ar(a, "half"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "ou_half_life", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


ou_half_life.__doc__ = """
Name:
    OU Half-Life

Description:
    log(0.5)/log(phi) for a fitted autoregressive slope in (0,1).

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    Estimate phi by regressing price on its first lag with intercept. For 0 < phi < 1 return
    -log(2)/log(phi).

Availability:
    The first complete window ends at bar 30 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Estimated half-life in bars.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 4. Default is 30.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: ou_half_life on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    ou_half_life:
        Estimated half-life in bars.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.ou_half_life(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.ou_half_life(length=32, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ou_half_life", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ou_half_life)


if __name__ == "__main__":
    test()
