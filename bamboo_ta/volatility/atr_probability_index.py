"""Closed-candle Atr Probability Index calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._chart_windows import maximum_period, pooled_spread, tail_score
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_probability_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate the source tail score for an 8.5 ATR move from pooled highs and lows over at least eight bars. This approximation is not a calibrated probability."""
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
    period = maximum_period(length)
    distance = 8.5 * chart_atr(high, low, close, period)
    upper = close + distance
    lower = close - distance
    dispersion = pooled_spread(high, low, period)
    z = ratio(distance, length * dispersion) / np.sqrt(2)
    score = tail_score(z)
    result = pd.DataFrame(
        {"atpi_upper": upper, "atpi_lower": lower, "atpi_score": score}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


atr_probability_index.__doc__ = """
Name:
    Atr Probability Index

Description:
    Estimate the source tail score for an 8.5 ATR move from pooled highs and lows over at
    least eight bars. This approximation is not a calibrated probability.

Sources:
    Probability of ATR Index (On-chart) by racer8, Pine v4, revision 235324 (MPL-2.0).
    https://www.tradingview.com/script/x1Qxumko/

Formula:
    period = maximum_period(length)
    distance = 8.5 * chart_atr(high, low, close, period)
    upper = close + distance
    lower = close - distance
    dispersion = pooled_spread(high, low, period)
    z = ratio(distance, length * dispersion) / np.sqrt(2)
    score = tail_score(z)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: atpi_upper=7, atpi_lower=7, atpi_score=7.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Estimate the source tail score for an 8.5 ATR move from pooled highs and lows over at
    least eight bars. Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atpi_upper, atpi_lower, atpi_score.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    atpi_upper:
        Value of upper on the current candle.
    atpi_lower:
        Value of lower on the current candle.
    atpi_score:
        Value of score on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['atpi_upper', 'atpi_lower', 'atpi_score']] = bta.atr_probability_index(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.atr_probability_index(length=10, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_probability_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_probability_index)


if __name__ == "__main__":
    test()
