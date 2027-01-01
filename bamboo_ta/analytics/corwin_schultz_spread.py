"""Closed-bar corwin schultz spread."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def corwin_schultz_spread(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Average Corwin-Schultz fractional spreads. Let B be the sum of two squared log ranges, G their combined squared log range, K = 3 - 2 sqrt(2). Compute 2 tanh(max(0,(sqrt(2B)-sqrt(B))/K-sqrt(G/K))/2)."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
        )
    ):
        return None
    if not core.validate(high, low):
        return None
    high = core.clean(high)
    low = core.clean(low)
    result = core.spread(high, low).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, high.index, "corwin_schultz_spread", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


corwin_schultz_spread.__doc__ = """
Name:
    Corwin-Schultz Spread

Description:
    Average Corwin-Schultz fractional spreads. Let B be the sum of two squared log ranges, G
    their combined squared log range, K = 3 - 2 sqrt(2). Compute 2
    tanh(max(0,(sqrt(2B)-sqrt(B))/K-sqrt(G/K))/2).

Sources:
    Corwin and Schultz two-day high-low spread estimator, applied to consecutive bars.

Formula:
    result = spread(high, low).rolling(length).mean()

Availability:
    Requires 21 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Nonnegative fractional spread estimate.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: corwin_schultz_spread on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    corwin_schultz_spread:
        Nonnegative fractional spread estimate.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.corwin_schultz_spread(df['high'], df['low'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.corwin_schultz_spread(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("corwin_schultz_spread", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(corwin_schultz_spread)


if __name__ == "__main__":
    test()
