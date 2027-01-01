"""Closed-candle Price Heat Meter calculations."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_heat_meter(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure price position and retain the heat observed immediately after a local extreme."""
    positive(length=length)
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
    top = highest(high, length)
    floor = lowest(low, length)
    x = ratio(100 * (close - floor), top - floor)
    values = (
        x,
        x.where((top.shift() == high.shift()) & (high < top)).ffill(),
        x.where((floor.shift() == low.shift()) & (low > floor)).ffill(),
    )
    result = pd.DataFrame(
        dict(zip(["phm_percent", "phm_peak", "phm_trough"], values, strict=True)), index=high.index
    )
    for label in []:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_heat_meter.__doc__ = """
Name:
    Price Heat Meter

Description:
    Measure price position and retain the heat observed immediately after a local extreme.

Sources:
    Price Heat Meter [ChartPrime] by ChartPrime, Pine v6, revision 238312 (MPL-2.0).
    https://www.tradingview.com/script/zeQGgUkW-Price-Heat-Meter-ChartPrime/

Formula:
    Use available highs and lows from the first candle. Normalize close into this range and
    hold the heat on the first lower high or higher low after a window extreme. Flat ranges
    have no score.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Price percentile in range. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 50.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns phm_percent, phm_peak, phm_trough. Empty input returns None. A
    prefix adds prefix_ before each column.

Column meaning + practical usage:
    phm_percent:
        Price percentile in range.
    phm_peak:
        Last heat following a peak.
    phm_trough:
        Last heat following a trough.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['phm_percent', 'phm_peak', 'phm_trough']] = bta.price_heat_meter(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.price_heat_meter(df['high'], df['low'], df['close'])
    feature = result['phm_percent']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.price_heat_meter(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_heat_meter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_heat_meter)


if __name__ == "__main__":
    test()
