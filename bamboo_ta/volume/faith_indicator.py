"""Closed-candle Faith Indicator calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import highest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def faith_indicator(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Grade expanding-volume highs versus lows using peak-normalized volume and signed tiers."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    volume = volume.astype(float)
    weight = 200 * ratio(volume, highest(volume, 30))
    buyers = choose((high > high.shift()) & (volume > volume.shift()), weight, 0)
    sellers = choose((low < low.shift()) & (volume > volume.shift()), weight, 0)
    spread = mean(buyers - sellers, length)
    size = abs(spread)
    grade = choose(
        size > 60,
        8,
        choose(size > 40, 6, choose(size > 20, 4, choose(size > 10, 2, choose(size > 0, 1, 0)))),
    )
    score = choose(spread < 0, -grade, grade)
    result = pd.DataFrame(
        {"faith_spread": spread, "faith_score": score.astype(int)}, index=high.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


faith_indicator.__doc__ = """
Name:
    Faith Indicator

Description:
    Grade expanding-volume highs versus lows using peak-normalized volume and signed tiers.

Sources:
    Faith Indicator by eykpunter, Pine v4, revision 214656 (MPL-2.0).
    https://www.tradingview.com/script/ev2TidhJ/

Formula:
    weight = 200 * ratio(volume, highest(volume, 30))
    buyers = choose((high > high.shift()) & (volume > volume.shift()), weight, 0)
    sellers = choose((low < low.shift()) & (volume > volume.shift()), weight, 0)
    spread = mean(buyers - sellers, length)
    size = abs(spread)
    grade = choose(size > 60, 8, choose(size > 40, 6, choose(size > 20, 4, choose(size > 10,
    2, choose(size > 0, 1, 0)))))
    score = choose(spread < 0, -grade, grade)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: faith_spread=9, faith_score=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Grade expanding-volume highs versus lows using peak-normalized volume and signed tiers.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns faith_spread, faith_score.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    faith_spread:
        Value of spread on the current candle.
    faith_score:
        Signed state for score.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['faith_spread', 'faith_score']] = bta.faith_indicator(df['high'], df['low'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.faith_indicator(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("faith_indicator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(faith_indicator)


if __name__ == "__main__":
    test()
