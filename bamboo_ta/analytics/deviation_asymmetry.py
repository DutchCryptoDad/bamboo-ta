"""Closed-bar deviation asymmetry."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def deviation_asymmetry(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Difference of positive and negative contributions to mean squared z-score."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    z = core.distance(close, length)
    result = (z.clip(lower=0).pow(2) - z.clip(upper=0).pow(2)).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "deviation_asymmetry", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


deviation_asymmetry.__doc__ = """
Name:
    Deviation Asymmetry

Description:
    Difference of positive and negative contributions to mean squared z-score.

Sources:
    Autoregressive models and trailing excursion statistics.

Formula:
    z = distance(close, length)
    result = (z.clip(lower=0).pow(2) - z.clip(upper=0).pow(2)).rolling(length).mean()

Availability:
    First possible observation on bar 39 by default, subject to nonzero sample dispersion and
    events. Read at the current close. Undefined ratios remain missing before optional
    filling.

Interpretation:
    Positive values indicate larger upward excursions.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: deviation_asymmetry on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    deviation_asymmetry:
        Positive values indicate larger upward excursions.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.deviation_asymmetry(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.deviation_asymmetry(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("deviation_asymmetry", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    A fitted mean-reversion model can become invalid after a structural break.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(deviation_asymmetry)


if __name__ == "__main__":
    test()
