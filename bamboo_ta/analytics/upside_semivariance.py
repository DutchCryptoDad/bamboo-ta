"""Closed-bar upside semivariance."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def upside_semivariance(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Mean squared positive log returns over all bars."""
    length = core.count(length, 2)
    if any(verify_series(value, 1) is None for value in (close,)):
        return None
    if not core.validate(close):
        return None
    close = core.clean(close)
    result = core.log(close).diff().clip(lower=0).pow(2).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, close.index, "upside_semivariance", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


upside_semivariance.__doc__ = """
Name:
    Upside Semivariance

Description:
    Mean squared positive log returns over all bars.

Sources:
    OHLC range estimators and realized variation definitions, expressed in unannualized units.

Formula:
    result = log(close).diff().clip(lower=0).pow(2).rolling(length).mean()

Availability:
    Requires 21 closes by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive-side contribution to the second moment.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - length (int): Trailing observations. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: upside_semivariance on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    upside_semivariance:
        Positive-side contribution to the second moment.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.upside_semivariance(df['close'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.upside_semivariance(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("upside_semivariance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Returns are decimal fractions. Do not mix bar intervals without rescaling.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(upside_semivariance)


if __name__ == "__main__":
    test()
