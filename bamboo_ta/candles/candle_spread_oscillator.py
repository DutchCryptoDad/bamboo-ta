"""Closed-candle Candle Spread Oscillator calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def candle_spread_oscillator(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 500,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Hull smooth signed body fractions and flag zero crossings."""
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
    value = hull(ratio(close - open_, high - low), length)
    bull = cross_up(value)
    bear = cross_down(value)
    result = pd.DataFrame(
        {"cso_value": value, "cso_bull": bull.astype(int), "cso_bear": bear.astype(int)},
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


candle_spread_oscillator.__doc__ = """
Name:
    Candle Spread Oscillator

Description:
    Hull smooth signed body fractions and flag zero crossings.

Sources:
    Candle Spread Oscillator (CS0) by RWCS_LTD, Pine v6, revision 200776 (MPL-2.0).
    https://www.tradingview.com/script/SopePquY/

Formula:
    value = hull(ratio(close - open_, high - low), length)
    bull = cross_up(value)
    bear = cross_down(value)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cso_value=520, cso_bull=0, cso_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Hull smooth signed body fractions and flag zero crossings. Read the current row before
    applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 500.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cso_value, cso_bull, cso_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cso_value:
        Value of value on the current candle.
    cso_bull:
        Event flag for bull (1 when true, otherwise 0).
    cso_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cso_value', 'cso_bull', 'cso_bear']] = bta.candle_spread_oscillator(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.candle_spread_oscillator(length=400, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("candle_spread_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(candle_spread_oscillator)


if __name__ == "__main__":
    test()
