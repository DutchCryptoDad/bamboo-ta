"""Closed-candle Pivot Price Change Rate calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import pivot
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pivot_price_change_rate(
    high: pd.Series,
    low: pd.Series,
    depth: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure the largest excursion since each confirmed price anchor."""
    positive(depth=depth)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)

    def excursion(top, bottom):
        point = pivot(top, depth, depth)
        reset = pivot(-bottom, depth, depth).notna()
        recent = bottom.rolling(depth).min()
        enabled = False
        anchor = 0.0
        level = np.nan
        active = []
        for p, r, x, tail in zip(point, reset, bottom, recent):
            enabled = enabled or r
            if np.isfinite(p) and (enabled or (anchor != 0 and p > anchor)):
                anchor = p
                level = tail
                enabled = False
            else:
                level = min(level, x)
            active.append(100 * (anchor - level) / abs(anchor) if anchor else np.nan)
        return active

    values = excursion(-low, -high), excursion(high, low)
    result = pd.DataFrame(
        dict(zip(["pcr_rise", "pcr_drop"], values, strict=True)), index=high.index
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


pivot_price_change_rate.__doc__ = """
Name:
    Pivot Price Change Rate

Description:
    Measure the largest excursion since each confirmed price anchor.

Sources:
    Price Change Rate by Pivot Points - Dynamic by LonesomeTheBlue, Pine v4, revision 215051 (MPL-2.0).
    https://www.tradingview.com/script/fF9awgL7-Price-Change-Rate-by-Pivot-Points-Dynamic/

Formula:
    After an opposing pivot enables a side, keep improving its anchor until the next opposing
    pivot. Report the percentage excursion through the current candle excluding the anchor
    itself. Confirmations occur depth bars late.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Percentage gain since the tracked low. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - depth (int): Pivot depth in bars. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pcr_rise, pcr_drop. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    pcr_rise:
        Percentage gain since the tracked low.
    pcr_drop:
        Percentage drawdown since the tracked high.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pcr_rise', 'pcr_drop']] = bta.pivot_price_change_rate(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.pivot_price_change_rate(df['high'], df['low'])
    feature = result['pcr_rise']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.pivot_price_change_rate(depth=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_price_change_rate", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pivot_price_change_rate)


if __name__ == "__main__":
    test()
