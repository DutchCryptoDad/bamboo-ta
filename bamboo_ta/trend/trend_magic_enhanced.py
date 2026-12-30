"""Closed-candle Trend Magic Enhanced calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trend_magic_enhanced(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    period: int = 5,
    factor: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Trail a true range stop on the side selected by the close CCI."""
    positive(length=length)
    positive(period=period)
    bounded(factor, 0)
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
    span = np.fmax(high, close.shift()) - np.fmin(low, close.shift())
    width = mean(span, period) * factor
    positive_cci = (close >= mean(close, length)) & (
        close.rolling(length).max() > close.rolling(length).min()
    )
    last = 0.0
    track = []
    for bullish, a, b in zip(positive_cci, low - width, high + width):
        last = max(a, last) if bullish else min(b, last)
        track.append(last)
        if np.isnan(last):
            last = 0.0
    line = pd.Series(track, index=close.index)
    values = line, hold(cross_up(low - line), cross_down(high - line))
    result = pd.DataFrame(
        dict(zip(["tme_line", "tme_state"], values, strict=True)), index=high.index
    )
    for label in ["tme_state"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trend_magic_enhanced.__doc__ = """
Name:
    Trend Magic Enhanced

Description:
    Trail a true range stop on the side selected by the close CCI.

Sources:
    Trend Magic Enhanced [AlgoAlpha] by AlgoAlpha, Pine v5, revision 174472 (MPL-2.0).
    https://www.tradingview.com/script/64xgEdlW-Trend-Magic-Enhanced-AlgoAlpha/

Formula:
    Use the unsmoothed source mode. Compare close to its full mean for the CCI sign. Raise the
    prior line to low minus scaled mean true range or lower it to high plus that distance.
    Start from zero and retain direction until the opposite cross.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    CCI directed line. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 20.
    - period (int): Secondary window in bars. Default is 5.
    - factor (float): Non-negative scale factor. Default is 2.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tme_line, tme_state. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    tme_line:
        CCI directed line.
    tme_state:
        One after low crosses above the line and minus one after high crosses below.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tme_line', 'tme_state']] = bta.trend_magic_enhanced(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.trend_magic_enhanced(df['high'], df['low'], df['close'])
    feature = result['tme_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.trend_magic_enhanced(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trend_magic_enhanced", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trend_magic_enhanced)


if __name__ == "__main__":
    test()
