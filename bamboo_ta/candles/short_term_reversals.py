"""Closed-candle Short Term Reversals calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def short_term_reversals(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    zone: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Test closing price reversals using the outer zone percent of each range and the previous high and low."""
    positive(zone=zone)
    if zone > 50:
        raise ValueError("zone cannot exceed 50 percent")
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
    width = (high - low) * zone / 100
    lower = (high < high.shift()) & (low < low.shift())
    higher = (high > high.shift()) & (low > low.shift())
    bull = lower & (open_ < low + width) & (close > high - width) & (close > close.shift())
    bear = higher & (open_ > high - width) & (close < low + width) & (close < close.shift())
    result = pd.DataFrame(
        {"strv_bull": bull.astype(int), "strv_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


short_term_reversals.__doc__ = """
Name:
    Short Term Reversals

Description:
    Test closing price reversals using the outer zone percent of each range and the previous
    high and low.

Sources:
    Auto Analysis Short-term Reversals Exploration by ceyhun, Pine v4, revision 196417 (MPL-2.0).
    https://www.tradingview.com/script/P7QQl4HJ/

Formula:
    width = (high - low) * zone / 100
    lower = (high < high.shift()) & (low < low.shift())
    higher = (high > high.shift()) & (low > low.shift())
    bull = lower & (open_ < low + width) & (close > high - width) & (close > close.shift())
    bear = higher & (open_ > high - width) & (close < low + width) & (close < close.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: strv_bull=0, strv_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Test closing price reversals using the outer zone percent of each range and the previous
    high and low. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - zone (int): Edge width as percent of range. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns strv_bull, strv_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    strv_bull:
        Event flag for bull (1 when true, otherwise 0).
    strv_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['strv_bull', 'strv_bear']] = bta.short_term_reversals(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.short_term_reversals(zone=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("short_term_reversals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(short_term_reversals)


if __name__ == "__main__":
    test()
