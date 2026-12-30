"""Closed-bar profile entropy."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def profile_entropy(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    bins: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Shannon entropy of volume shares divided by log bin count. Use equal-width bins over the trailing close range."""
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
    result = core.distribution(close, volume, length, "entropy", bins)
    offset = get_offset(offset)
    result = core.output(result, close.index, "profile_entropy", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


profile_entropy.__doc__ = """
Name:
    Profile Entropy

Description:
    Shannon entropy of volume shares divided by log bin count. Use equal-width bins over the
    trailing close range.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    result = distribution(close, volume, length, 'entropy', bins)

Availability:
    The first complete window ends at bar 20 with defaults. Read at the current close.
    Undefined ratios remain missing before optional filling.

Interpretation:
    Near zero for concentrated trading.

Parameters:
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - bins (int): Equal-width price bins. Minimum two. Default is 12.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: profile_entropy on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    profile_entropy:
        Near zero for concentrated trading.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.profile_entropy(df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.profile_entropy(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("profile_entropy", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(profile_entropy)


if __name__ == "__main__":
    test()
