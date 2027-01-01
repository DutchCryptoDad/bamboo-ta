"""Closed-bar band reentry delay."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def band_reentry_delay(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Number of outside bars reported only at reentry into a one-deviation band."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    z = core.distance(close, length)
    result = core.deviation_time(z).shift().where((z.abs() <= 1) & (z.shift().abs() > 1))
    offset = get_offset(offset)
    result = core.output(result, close.index, "band_reentry_delay", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


band_reentry_delay.__doc__ = """
Name:
    Band Reentry Delay

Description:
    Number of outside bars reported only at reentry into a one-deviation band.

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    z = distance(close, length)
    result = deviation_time(z).shift().where((z.abs() <= 1) & (z.shift().abs() > 1))

Availability:
    First possible observation on bar 21 by default, subject to nonzero sample dispersion and
    events. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    Sparse duration in bars of completed excursions.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: band_reentry_delay on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    band_reentry_delay:
        Sparse duration in bars of completed excursions.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.band_reentry_delay(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.band_reentry_delay(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("band_reentry_delay", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(band_reentry_delay)


if __name__ == "__main__":
    test()
