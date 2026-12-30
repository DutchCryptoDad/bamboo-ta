"""Absorption Bubbles for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def absorption_bubbles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 100,
    threshold: float = 0.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify high volume candles whose midpoint falls within a wick. This is a price-volume proxy for absorption."""
    positive(length=length)
    bounded(threshold, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Divide volume by its population deviation without subtracting the mean.
    score = ratio(volume, deviation(volume, length))
    mid = (high + low) / 2
    values = (
        score,
        (score >= threshold) & (mid <= np.minimum(open_, close)),
        (score >= threshold) & (mid >= np.maximum(open_, close)),
    )
    result = pd.DataFrame(
        dict(zip(["absorb_scaled", "absorb_buy", "absorb_sell"], values, strict=True)),
        index=open_.index,
    )
    for label in ["absorb_buy", "absorb_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


absorption_bubbles.__doc__ = """
Name:
    Absorption Bubbles

Description:
    Identify high volume candles whose midpoint falls within a wick. This is a price-volume
    proxy for absorption.

Sources:
    Absorption Bubbles by profitprotrading, Pine v6, revision 206346 (MPL-2.0).
    https://www.tradingview.com/script/XgGsTIMi-Absorption-Bubbles/

Formula:
    Divide volume by its population deviation without subtracting the mean. Test midpoint
    against body edges after a full volume window. A centered doji can qualify on both sides.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Volume in deviation units. Read flags on the bar that confirms the condition.

Parameters:
    - open_ (pd.Series): Aligned candle open values.
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - volume (pd.Series): Aligned candle volume values.
    - length (int): Primary observation window or period. Default is 100.
    - threshold (float): Boundary multiplier or proximity limit. Default is 0.1.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns absorb_scaled, absorb_buy, absorb_sell. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    absorb_scaled:
        Volume in deviation units.
    absorb_buy:
        Midpoint at or below body with qualifying volume.
    absorb_sell:
        Midpoint at or above body with qualifying volume.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['absorb_scaled', 'absorb_buy', 'absorb_sell']] = bta.absorption_bubbles(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Inspect one output
    result = bta.absorption_bubbles(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['absorb_scaled']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.absorption_bubbles(length=102, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("absorption_bubbles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['absorb_sell'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(absorption_bubbles)


if __name__ == "__main__":
    test()
