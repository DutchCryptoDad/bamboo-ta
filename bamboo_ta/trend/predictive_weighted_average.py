"""Closed-candle Predictive Weighted Average calculation."""

import numpy as np
import pandas as pd

from bamboo_ta._chart_windows import ended, first
from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def predictive_weighted_average(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Extrapolate a double weighted OHLC average and apply the source trigger weights of five, three and two."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    price = (open_ + high + low + close) / 4
    first_pass = weighted(price, length)
    prediction = 2 * first_pass - weighted(first_pass, length)
    trigger = (5 * prediction + 3 * prediction.shift() + 2 * prediction.shift(2)) / 10
    line = np.maximum(prediction, trigger)
    active = (prediction > trigger) & (prediction > prediction.shift())
    entry = first(active)
    exit_signal = ended(active)
    result = pd.DataFrame(
        {
            "pwa_prediction": prediction,
            "pwa_trigger": trigger,
            "pwa_line": line,
            "pwa_entry": entry.astype(int),
            "pwa_exit_signal": exit_signal.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


predictive_weighted_average.__doc__ = """
Name:
    Predictive Weighted Average

Description:
    Extrapolate a double weighted OHLC average and apply the source trigger weights of five,
    three and two.

Sources:
    predictive_moving_average by palitoj_endthen, Pine v5, revision 4007 (MPL-2.0).
    https://www.tradingview.com/script/Gjd2SKJF/

Formula:
    price = (open_ + high + low + close) / 4
    first_pass = weighted(price, length)
    prediction = 2 * first_pass - weighted(first_pass, length)
    trigger = (5 * prediction + 3 * prediction.shift() + 2 * prediction.shift(2)) / 10
    line = np.maximum(prediction, trigger)
    active = (prediction > trigger) & (prediction > prediction.shift())
    entry = first(active)
    exit_signal = ended(active)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: pwa_prediction=12, pwa_trigger=14, pwa_line=14, pwa_entry=0, pwa_exit_signal=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Extrapolate a double weighted OHLC average and apply the source trigger weights of five,
    three and two. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pwa_prediction, pwa_trigger, pwa_line, pwa_entry, pwa_exit_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pwa_prediction:
        Value of prediction on the current candle.
    pwa_trigger:
        Value of trigger on the current candle.
    pwa_line:
        Value of line on the current candle.
    pwa_entry:
        Event flag for entry (1 when true, otherwise 0).
    pwa_exit_signal:
        Event flag for exit signal (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pwa_prediction', 'pwa_trigger', 'pwa_line', 'pwa_entry', 'pwa_exit_signal']] = bta.predictive_weighted_average(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.predictive_weighted_average(length=9, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("predictive_weighted_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(predictive_weighted_average)


if __name__ == "__main__":
    test()
