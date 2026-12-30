"""Closed-bar low volume nodes."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def low_volume_nodes(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    bins: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Midpoint of the least active nonempty bin with lower ties preferred. Use equal-width bins over the trailing close range."""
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
    result = core.distribution(close, volume, length, "low", bins)
    offset = get_offset(offset)
    result = core.output(result, close.index, "low_volume_nodes", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


low_volume_nodes.__doc__ = """
Name:
    Low Volume Nodes

Description:
    Midpoint of the least active nonempty bin with lower ties preferred. Use equal-width bins
    over the trailing close range.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = distribution(close, volume, length, 'low', bins)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Location of a thinly traded price interval.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - bins (int): Equal-width intervals across trailing closing prices. Default is 12.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: low_volume_nodes on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    low_volume_nodes:
        Location of a thinly traded price interval.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.low_volume_nodes(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.low_volume_nodes(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("low_volume_nodes", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(low_volume_nodes)


if __name__ == "__main__":
    test()
