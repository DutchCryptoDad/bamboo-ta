"""Closed-candle Amazing Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def amazing_oscillator(
    high: pd.Series,
    low: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Center Wilder RSI of the 5 minus 34 midpoint spread and flag returns through minus or plus 30."""
    positive(length=length)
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
    mid = (high + low) / 2
    awesome = mean(mid, 5) - mean(mid, 34)
    value = rsi(awesome, length) - 50
    bull = cross_up(value + 30)
    bear = cross_down(value - 30)
    result = pd.DataFrame(
        {"amaz_value": value, "amaz_bull": bull.astype(int), "amaz_bear": bear.astype(int)},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


amazing_oscillator.__doc__ = """
Name:
    Amazing Oscillator

Description:
    Center Wilder RSI of the 5 minus 34 midpoint spread and flag returns through minus or plus
    30.

Sources:
    Amazing Oscillator (AO) [Algoalpha] by AlgoAlpha, Pine v5, revision 216085 (MPL-2.0).
    https://www.tradingview.com/script/g9j9piQE/

Formula:
    mid = (high + low) / 2
    awesome = mean(mid, 5) - mean(mid, 34)
    value = rsi(awesome, length) - 50
    bull = cross_up(value + 30)
    bear = cross_down(value - 30)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: amaz_value=53, amaz_bull=0, amaz_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Center Wilder RSI of the 5 minus 34 midpoint spread and flag returns through minus or plus
    30. Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns amaz_value, amaz_bull, amaz_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    amaz_value:
        Value of value on the current candle.
    amaz_bull:
        Event flag for bull (1 when true, otherwise 0).
    amaz_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['amaz_value', 'amaz_bull', 'amaz_bear']] = bta.amazing_oscillator(df['high'], df['low'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.amazing_oscillator(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("amazing_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(amazing_oscillator)


if __name__ == "__main__":
    test()
