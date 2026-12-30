"""Closed-bar high low liquidity ratio."""

import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def high_low_liquidity_ratio(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Mean quantity traded per unit of bar range."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
            volume,
        )
    ):
        return None
    if not core.validate(high, low, volume):
        return None
    high = core.clean(high)
    low = core.clean(low)
    volume = core.clean(volume)
    result = core.ratio(volume, high - low).rolling(length).mean()
    offset = get_offset(offset)
    result = core.output(result, high.index, "high_low_liquidity_ratio", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


high_low_liquidity_ratio.__doc__ = """
Name:
    High Low Liquidity Ratio

Description:
    Mean quantity traded per unit of bar range.

Sources:
    OHLCV liquidity estimators using bar-level observations.

Formula:
    result = ratio(volume, high - low).rolling(length).mean()

Availability:
    Requires 20 valid observations by default. Read at the current close. Undefined ratios
    remain missing before optional filling.

Interpretation:
    Higher ratios indicate more quantity within narrow ranges.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: high_low_liquidity_ratio on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    high_low_liquidity_ratio:
        Higher ratios indicate more quantity within narrow ranges.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.high_low_liquidity_ratio(df['high'], df['low'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.high_low_liquidity_ratio(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("high_low_liquidity_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Prices and reported volumes are proxies for execution conditions.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_low_liquidity_ratio)


if __name__ == "__main__":
    test()
