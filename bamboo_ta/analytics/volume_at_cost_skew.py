"""Closed-bar volume at cost skew."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def volume_at_cost_skew(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Third central moment of closes weighted by volume, divided by weighted population deviation cubed."""
    length = core.count(length, 2)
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
    result = core.distribution(close, volume, length, "skew", 1)
    offset = get_offset(offset)
    result = core.output(result, close.index, "volume_at_cost_skew", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


volume_at_cost_skew.__doc__ = """
Name:
    Volume At Cost Skew

Description:
    Third central moment of closes weighted by volume, divided by weighted population
    deviation cubed.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = distribution(close, volume, length, 'skew', 1)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Positive values indicate an upper tail of volume at higher prices.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: volume_at_cost_skew on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    volume_at_cost_skew:
        Positive values indicate an upper tail of volume at higher prices.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.volume_at_cost_skew(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.volume_at_cost_skew(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_at_cost_skew", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_at_cost_skew)


if __name__ == "__main__":
    test()
