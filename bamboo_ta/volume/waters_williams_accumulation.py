"""Closed-candle Waters Williams Accumulation calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def waters_williams_accumulation(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Average normalized high-to-open and close-to-low distances. Volume is not an input."""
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
    raw = 50 * ratio(high - open_ + close - low, high - low)
    signal = mean(raw, length)
    result = pd.DataFrame({"wwa_raw": raw, "wwa_signal": signal}, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


waters_williams_accumulation.__doc__ = """
Name:
    Waters Williams Accumulation

Description:
    Average normalized high-to-open and close-to-low distances. Volume is not an input.

Sources:
    Waters-Williams A/D Oscillator by EduardoMattje, Pine v4, revision 184644 (MPL-2.0).
    https://www.tradingview.com/script/F1Bx9rzd/

Formula:
    raw = 50 * ratio(high - open_ + close - low, high - low)
    signal = mean(raw, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: wwa_raw=0, wwa_signal=2.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Average normalized high-to-open and close-to-low distances. Read the current row before
    applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns wwa_raw, wwa_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    wwa_raw:
        Value of raw on the current candle.
    wwa_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['wwa_raw', 'wwa_signal']] = bta.waters_williams_accumulation(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.waters_williams_accumulation(length=4, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("waters_williams_accumulation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(waters_williams_accumulation)


if __name__ == "__main__":
    test()
