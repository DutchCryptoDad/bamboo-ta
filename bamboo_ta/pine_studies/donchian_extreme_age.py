"""Donchian extreme age on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import cross_up, highest, lowest, since
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def donchian_extreme_age(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare elapsed bars since the channel high and low. Direction is one after a newer high and two after a newer low."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    upper = highest(high, length)
    lower = lowest(low, length)
    middle = (upper + lower) / 2
    since_high = since(high == upper)
    since_low = since(low == lower)
    direction = choose(since_high > since_low, 2, choose(since_low > since_high, 1, 0))
    bull = cross_up(close - middle)
    bear = cross_up(middle - close)
    table = pd.DataFrame(
        {
            "donchian_extreme_age_middle": middle,
            "donchian_extreme_age_since_high": since_high,
            "donchian_extreme_age_since_low": since_low,
            "donchian_extreme_age_direction": direction.astype(int),
            "donchian_extreme_age_bull": bull.astype(int),
            "donchian_extreme_age_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


donchian_extreme_age.__doc__ = """
Name:
    Donchian Extreme Age

Description:
    Compare elapsed bars since the channel high and low. Direction is one after a newer
    high and two after a newer low.

Sources:
    Advanced Donchian Channels by SamRecio, Pine v5, revision 2724 (MPL-2.0).
    https://www.tradingview.com/script/TRYeJZDd-Advanced-Donchian-Channels/

Formula:
    upper = highest(high, length)
    lower = lowest(low, length)
    middle = (upper + lower) / 2
    since_high = since(high == upper)
    since_low = since(low == lower)
    direction = choose(since_high > since_low, 2, choose(since_low > since_high, 1, 0))
    bull = cross_up(close - middle)
    bear = cross_up(middle - close)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    middle=0, since_high=0, since_low=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare elapsed bars since the channel high and low. Direction is one after a newer
    high and two after a newer low.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns donchian_extreme_age_middle, donchian_extreme_age_since_high, donchian_extreme_age_since_low, donchian_extreme_age_direction, donchian_extreme_age_bull, donchian_extreme_age_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    donchian_extreme_age_middle:
        Current value of (upper + lower) / 2.
    donchian_extreme_age_since_high:
        Current value of since(high == upper).
    donchian_extreme_age_since_low:
        Current value of since(low == lower).
    donchian_extreme_age_direction:
        1 when true, otherwise 0. choose(since_high > since_low, 2, choose(since_low
        > since_high, 1, 0)).
    donchian_extreme_age_bull:
        1 when true, otherwise 0. cross_up(close - middle).
    donchian_extreme_age_bear:
        1 when true, otherwise 0. cross_up(middle - close).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['donchian_extreme_age_middle', 'donchian_extreme_age_since_high', 'donchian_extreme_age_since_low', 'donchian_extreme_age_direction', 'donchian_extreme_age_bull', 'donchian_extreme_age_bear']] = bta.donchian_extreme_age(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.donchian_extreme_age(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("donchian_extreme_age", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(donchian_extreme_age)


if __name__ == "__main__":
    test()
