"""Closed-bar vwap distance in atr."""

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    apply_offset_and_fill,
    get_offset,
    resolve_fillna,
    verify_series,
)

from . import _core as core


def vwap_distance_in_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.Series | None:
    """Distance of close from rolling VWAP in mean true range units, using prior close for every true range."""
    length = core.count(length, 2)
    if any(
        verify_series(value, 1) is None
        for value in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    if not core.validate(high, low, close, volume):
        return None
    high = core.clean(high)
    low = core.clean(low)
    close = core.clean(close)
    volume = core.clean(volume)
    prior = close.shift()
    tr = np.maximum(high, prior) - np.minimum(low, prior)
    result = core.ratio(close - core.weighted(close, volume, length), tr.rolling(length).mean())
    offset = get_offset(offset)
    result = core.output(result, high.index, "vwap_distance_in_atr", prefix)
    return apply_offset_and_fill(result, offset=offset, fillna=resolve_fillna(fillna))


vwap_distance_in_atr.__doc__ = """
Name:
    VWAP Distance in ATR

Description:
    Distance of close from rolling VWAP in mean true range units, using prior close for every
    true range.

Sources:
    Empirical volume-weighted price distribution using close as the bar price.

Formula:
    prior = close.shift()
    tr = np.maximum(high, prior) - np.minimum(low, prior)
    result = ratio(close - weighted(close, volume, length), tr.rolling(length).mean())

Availability:
    Requires 21 complete bars by default. Read at the current close. Undefined ratios remain
    missing before optional filling.

Interpretation:
    Signed units of average volatility.

Parameters:
    - high (pd.Series): High prices.
    - low (pd.Series): Low prices.
    - close (pd.Series): Closing prices or the ordered series under study.
    - volume (pd.Series): Traded quantity.
    - length (int): Trailing bars. Minimum 2. Default is 20.
    - offset (int): Shift in rows after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shift. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.Series: vwap_distance_in_atr on the original index. A prefix adds prefix_.
    Empty inputs return None.

Column meaning + practical usage:
    vwap_distance_in_atr:
        Signed units of average volatility.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct call
    value = bta.vwap_distance_in_atr(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Customize the frame calculation
    alternate = df.bta.vwap_distance_in_atr(length=22, lookahead=False)

    # Method 3: Retrieve a named pipeline result
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vwap_distance_in_atr", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Closing-price allocation approximates trade-level volume profiles.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vwap_distance_in_atr)


if __name__ == "__main__":
    test()
