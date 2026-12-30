"""Atr tail bands on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def atr_tail_bands(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 84,
    window: int = 84,
    multiplier: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare upper minus lower wick in ATR units with a moving average and population-deviation bands."""
    positive(length=length)
    positive(window=window)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    tail = ratio(
        high - maximum(close, open_) - (minimum(close, open_) - low),
        chart_atr(high, low, close, length),
    )
    center = mean(tail, window)
    width = multiplier * deviation(tail, window)
    upper = center + width
    lower = center - width
    table = pd.DataFrame(
        {
            "atr_tail_bands_tail": tail,
            "atr_tail_bands_center": center,
            "atr_tail_bands_upper": upper,
            "atr_tail_bands_lower": lower,
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


atr_tail_bands.__doc__ = """
Name:
    Atr Tail Bands

Description:
    Compare upper minus lower wick in ATR units with a moving average and population-
    deviation bands.

Sources:
    Tail Indicator - 84 by RicardoSantos, Pine v5, revision 4683 (MPL-2.0).
    https://www.tradingview.com/script/akOjIG4o-Tail-Indicator-84/

Formula:
    tail = ratio(high - maximum(close, open_) - (minimum(close, open_) - low),
    chart_atr(high, low, close, length))
    center = mean(tail, window)
    width = multiplier * deviation(tail, window)
    upper = center + width
    lower = center - width

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    tail=83, center=166, upper=166, lower=166.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare upper minus lower wick in ATR units with a moving average and population-
    deviation bands.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 84.
    - window (int): Window in bars. Positive integer. Default is 84.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns atr_tail_bands_tail, atr_tail_bands_center, atr_tail_bands_upper, atr_tail_bands_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    atr_tail_bands_tail:
        Current value of ratio(high - maximum(close, open_) - (minimum(close, open_)
        - low), chart_atr(high, low, close, length)).
    atr_tail_bands_center:
        Current value of mean(tail, window).
    atr_tail_bands_upper:
        Current value of center + width.
    atr_tail_bands_lower:
        Current value of center - width.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['atr_tail_bands_tail', 'atr_tail_bands_center', 'atr_tail_bands_upper', 'atr_tail_bands_lower']] = bta.atr_tail_bands(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.atr_tail_bands(length=85, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("atr_tail_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(atr_tail_bands)


if __name__ == "__main__":
    test()
