"""Closed-candle Rolling ATR Bands calculations."""

import pandas as pd

from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_atr_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    width: float = 1.618,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate close breakouts from wick-only retests of smoothed ATR bands."""
    positive(length=length)
    bounded(width, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    span = width * chart_atr(high, low, close, length)
    a = seeded_rma(close + span, 3)
    b = seeded_rma(close - span, 3)
    values = a, b, close > a, close < b, (high > a) & (close <= a), (low < b) & (close >= b)
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "rab_upper",
                    "rab_lower",
                    "rab_break_high",
                    "rab_break_low",
                    "rab_retest_high",
                    "rab_retest_low",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["rab_break_high", "rab_break_low", "rab_retest_high", "rab_retest_low"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_atr_bands.__doc__ = """
Name:
    Rolling ATR Bands

Description:
    Separate close breakouts from wick-only retests of smoothed ATR bands.

Sources:
    Rolling ATR Bands | Flux Charts by fluxchart, Pine v5, revision 232351 (MPL-2.0).
    https://www.tradingview.com/script/uNANdsrd-Rolling-ATR-Bands-Flux-Charts/

Formula:
    Apply Wilder smoothing over three observations to close plus or minus width times Wilder
    ATR. Require length plus two bars. Return raw closed-bar conditions before the optional
    visual label cooldown.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Upper band. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 10.
    - width (float): Non-negative distance multiplier. Default is 1.618.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rab_upper, rab_lower, rab_break_high, rab_break_low,
    rab_retest_high, rab_retest_low. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    rab_upper:
        Upper band.
    rab_lower:
        Lower band.
    rab_break_high:
        Close above band.
    rab_break_low:
        Close below band.
    rab_retest_high:
        Upper wick without closing above.
    rab_retest_low:
        Lower wick without closing below.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rab_upper', 'rab_lower', 'rab_break_high', 'rab_break_low', 'rab_retest_high', 'rab_retest_low']] = bta.rolling_atr_bands(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.rolling_atr_bands(df['high'], df['low'], df['close'])
    feature = result['rab_upper']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.rolling_atr_bands(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_atr_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_atr_bands)


if __name__ == "__main__":
    test()
