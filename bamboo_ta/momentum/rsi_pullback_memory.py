"""Closed-candle Rsi Pullback Memory calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, since
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rsi_pullback_memory(
    high: pd.Series,
    length: int = 14,
    memory: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Accept high-price RSI midpoint crosses only after a recent 80 or 20 excursion."""
    positive(length=length, memory=memory)
    if any(verify_series(x, 1) is None for x in (high,)):
        return None
    high = high.astype(float)
    value = rsi(high, length)
    bull = cross_up(value - 50) & (since(value >= 80) <= memory)
    bear = cross_down(value - 50) & (since(value <= 20) <= memory)
    result = pd.DataFrame(
        {"rpm_value": value, "rpm_bull": bull.astype(int), "rpm_bear": bear.astype(int)},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rsi_pullback_memory.__doc__ = """
Name:
    Rsi Pullback Memory

Description:
    Accept high-price RSI midpoint crosses only after a recent 80 or 20 excursion.

Sources:
    Entry master RSI pullback by adampeterthompson, Pine v4, revision 218000 (MPL-2.0).
    https://www.tradingview.com/script/hrZUqBYi/

Formula:
    value = rsi(high, length)
    bull = cross_up(value - 50) & (since(value >= 80) <= memory)
    bear = cross_down(value - 50) & (since(value <= 20) <= memory)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rpm_value=14, rpm_bull=0, rpm_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Accept high-price RSI midpoint crosses only after a recent 80 or 20 excursion. Read the
    current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - length (int): Length in bars. Default is 14.
    - memory (int): Memory in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rpm_value, rpm_bull, rpm_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rpm_value:
        Value of value on the current candle.
    rpm_bull:
        Event flag for bull (1 when true, otherwise 0).
    rpm_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rpm_value', 'rpm_bull', 'rpm_bear']] = bta.rsi_pullback_memory(df['high'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.rsi_pullback_memory(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rsi_pullback_memory", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rsi_pullback_memory)


if __name__ == "__main__":
    test()
