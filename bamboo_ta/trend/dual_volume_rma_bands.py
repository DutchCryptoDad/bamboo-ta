"""Closed-candle Dual Volume Rma Bands calculation."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dual_volume_rma_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    fast: int = 14,
    slow: int = 21,
    atr_length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Build ATR bands around two volume-weighted Wilder typical prices. Exclude graphical trend coloring."""
    positive(fast=fast, slow=slow, atr_length=atr_length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    amount = (high + low + close) * volume / 3
    quick = ratio(seeded_rma(amount, fast), seeded_rma(volume, fast))
    smooth = ratio(seeded_rma(amount, slow), seeded_rma(volume, slow))
    mid = (quick + smooth) / 2
    width = 2 * chart_atr(high, low, close, atr_length)
    upper = mid + width
    lower = mid - width
    result = pd.DataFrame(
        {"dvr_quick": quick, "dvr_smooth": smooth, "dvr_upper": upper, "dvr_lower": lower},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dual_volume_rma_bands.__doc__ = """
Name:
    Dual Volume Rma Bands

Description:
    Build ATR bands around two volume-weighted Wilder typical prices. Exclude graphical trend
    coloring.

Sources:
    SuperTrend Dual RMA by honeydev9598, Pine v5, revision 184546 (MPL-2.0).
    https://www.tradingview.com/script/Ew3tyye4/

Formula:
    amount = (high + low + close) * volume / 3
    quick = ratio(seeded_rma(amount, fast), seeded_rma(volume, fast))
    smooth = ratio(seeded_rma(amount, slow), seeded_rma(volume, slow))
    mid = (quick + smooth) / 2
    width = 2 * chart_atr(high, low, close, atr_length)
    upper = mid + width
    lower = mid - width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dvr_quick=13, dvr_smooth=20, dvr_upper=20, dvr_lower=20.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Build ATR bands around two volume-weighted Wilder typical prices. Read the current row
    before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Default is 14.
    - slow (int): Slow in bars. Default is 21.
    - atr_length (int): Atr length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dvr_quick, dvr_smooth, dvr_upper, dvr_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dvr_quick:
        Value of quick on the current candle.
    dvr_smooth:
        Value of smooth on the current candle.
    dvr_upper:
        Value of upper on the current candle.
    dvr_lower:
        Value of lower on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dvr_quick', 'dvr_smooth', 'dvr_upper', 'dvr_lower']] = bta.dual_volume_rma_bands(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.dual_volume_rma_bands(fast=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dual_volume_rma_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dual_volume_rma_bands)


if __name__ == "__main__":
    test()
