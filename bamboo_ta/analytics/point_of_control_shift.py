"""Closed-bar point of control shift."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def point_of_control_shift(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    bins: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Difference between successive highest-volume bin midpoints. Lower bins win ties. Use equal-width bins over the trailing close range."""
    length = core.count(length, 2)
    bins = core.count(bins, 1)
    if any(
        verify_series(value, 1) is None
        for value in (
            close,
            volume,
        )
    ):
        return None
    if not core.validate(close, volume):
        return None
    close = core.clean(close)
    volume = core.clean(volume)
    result = core.distribution(close, volume, length, "high", bins).diff()
    offset = get_offset(offset)
    result = core.output(result, close.index, "point_of_control_shift", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


point_of_control_shift.__doc__ = """
Name:
    Point Of Control Shift

Description:
    Difference between successive highest-volume bin midpoints. Lower bins win ties. Use
    equal-width bins over the trailing close range.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = distribution(close, volume, length, 'high', bins).diff()

Availability:
    Requires 21 bars by default. Read at the current close. Undefined ratios remain missing
    before optional filling.

Interpretation:
    Positive shifts suggest migration upward.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - bins (int): Equal-width intervals across trailing closing prices. Default is 12.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: point_of_control_shift on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    point_of_control_shift:
        Positive shifts suggest migration upward.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.point_of_control_shift(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.point_of_control_shift(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("point_of_control_shift", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(point_of_control_shift)


if __name__ == "__main__":
    test()
