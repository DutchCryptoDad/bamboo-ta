"""Closed-bar reversion hit rate."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def reversion_hit_rate(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Conditional next-bar reentry frequency after a one-deviation excursion, using resolved pairs."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    z = core.distance(close, length)
    result = core.ratio(
        core.flags((z.shift().abs() > 1) & (z.abs() <= 1), z + z.shift()).rolling(length).sum(),
        core.flags(z.shift().abs() > 1, z.shift()).rolling(length).sum(),
    )
    offset = get_offset(offset)
    result = core.output(result, close.index, "reversion_hit_rate", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


reversion_hit_rate.__doc__ = """
Name:
    Reversion Hit Rate

Description:
    Conditional next-bar reentry frequency after a one-deviation excursion, using resolved
    pairs.

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    z = distance(close, length)
    result = ratio(flags((z.shift().abs() > 1) & (z.abs() <= 1), z + z.shift()).rolling(length).sum(), flags(z.shift().abs() > 1, z.shift()).rolling(length).sum())

Availability:
    First possible observation on bar 40 by default, subject to nonzero sample dispersion and
    events. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    One means all observed excursions returned inside immediately.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: reversion_hit_rate on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    reversion_hit_rate:
        One means all observed excursions returned inside immediately.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.reversion_hit_rate(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.reversion_hit_rate(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("reversion_hit_rate", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(reversion_hit_rate)


if __name__ == "__main__":
    test()
