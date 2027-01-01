"""Closed-bar band occupancy."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def band_occupancy(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Fraction of bars within their own trailing one-deviation band."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    z = core.distance(close, length)
    result = core.flags(z.abs() <= 1, z).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "band_occupancy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


band_occupancy.__doc__ = """
Name:
    Band Occupancy

Description:
    Fraction of bars within their own trailing one-deviation band.

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    z = distance(close, length)
    result = flags(z.abs() <= 1, z).rolling(length).mean()

Availability:
    First possible observation on bar 39 by default, subject to nonzero sample dispersion and
    events. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    High values imply frequent central observations.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: band_occupancy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    band_occupancy:
        High values imply frequent central observations.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.band_occupancy(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.band_occupancy(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("band_occupancy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(band_occupancy)


if __name__ == "__main__":
    test()
