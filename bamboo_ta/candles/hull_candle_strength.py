"""Closed-candle Hull Candle Strength calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, mean
from bamboo_ta._pine_stats import deviation, hull, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hull_candle_strength(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Hull smooth signed candle fullness in percent. Compare it with the middle of its own two-deviation bands and flag crossings in the default unweighted mode."""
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
    value = hull(100 * ratio(close - open_, high - low), length)
    center = mean(value, length)
    width = 2 * deviation(value, length)
    upper = center + width
    lower = center - width
    bull = cross_up(value - center)
    bear = cross_down(value - center)
    result = pd.DataFrame(
        {
            "hcs_value": value,
            "hcs_center": center,
            "hcs_upper": upper,
            "hcs_lower": lower,
            "hcs_bull": bull.astype(int),
            "hcs_bear": bear.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hull_candle_strength.__doc__ = """
Name:
    Hull Candle Strength

Description:
    Hull smooth signed candle fullness in percent. Compare it with the middle of its own
    two-deviation bands and flag crossings in the default unweighted mode.

Sources:
    Candle Strength Oscillator by SyntaxGeek by TradeSeekers, Pine v5, revision 219424 (MPL-2.0).
    https://www.tradingview.com/script/jAVIvkFc/

Formula:
    value = hull(100 * ratio(close - open_, high - low), length)
    center = mean(value, length)
    width = 2 * deviation(value, length)
    upper = center + width
    lower = center - width
    bull = cross_up(value - center)
    bear = cross_down(value - center)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: hcs_value=55, hcs_center=104, hcs_upper=104, hcs_lower=104, hcs_bull=0, hcs_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Hull smooth signed candle fullness in percent. Read the current row before applying any
    shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hcs_value, hcs_center, hcs_upper, hcs_lower, hcs_bull, hcs_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hcs_value:
        Value of value on the current candle.
    hcs_center:
        Value of center on the current candle.
    hcs_upper:
        Value of upper on the current candle.
    hcs_lower:
        Value of lower on the current candle.
    hcs_bull:
        Event flag for bull (1 when true, otherwise 0).
    hcs_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hcs_value', 'hcs_center', 'hcs_upper', 'hcs_lower', 'hcs_bull', 'hcs_bear']] = bta.hull_candle_strength(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.hull_candle_strength(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hull_candle_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hull_candle_strength)


if __name__ == "__main__":
    test()
