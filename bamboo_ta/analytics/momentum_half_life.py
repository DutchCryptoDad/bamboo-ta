"""Closed-bar momentum half life."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def momentum_half_life(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fit a first-order regression of returns with intercept and compute log(0.5)/log(phi)."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    r = core.ret(close)
    result = core.windows(r, length, lambda a: core.ar(a, "half"))
    offset = get_offset(offset)
    result = core.output(result, close.index, "momentum_half_life", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


momentum_half_life.__doc__ = """
Name:
    Momentum Half Life

Description:
    Fit a first-order regression of returns with intercept and compute log(0.5)/log(phi).

Sources:
    Bamboo TA price-path and benchmark-relative momentum definitions.

Formula:
    r = ret(close)
    result = windows(r, length, lambda a: ar(a, 'half'))

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Return persistence half-life in bars for slope strictly inside (0,1).

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: momentum_half_life on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    momentum_half_life:
        Return persistence half-life in bars for slope strictly inside (0,1).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.momentum_half_life(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.momentum_half_life(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_half_life", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use matching timestamps and units when comparing momentum across markets.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_half_life)


if __name__ == "__main__":
    test()
