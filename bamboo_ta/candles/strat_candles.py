"""Strat Candles for closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def strat_candles(
    high: pd.Series,
    low: pd.Series,
    lag: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Distinguish range compression, expansion and directional displacement."""
    positive(lag=lag)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float).round(9)
    low = low.astype(float).round(9)
    # Compare both extremes with lag bars ago after rounding prices to nine decimals.
    top = high.shift(lag)
    bottom = low.shift(lag)
    values = (
        (high < top) & (low > bottom),
        (high > top) & (low < bottom),
        (high > top) & (low > bottom),
        (high < top) & (low < bottom),
    )
    result = pd.DataFrame(
        dict(zip(["strat_inside", "strat_outside", "strat_up", "strat_down"], values, strict=True)),
        index=high.index,
    )
    for label in ["strat_inside", "strat_outside", "strat_up", "strat_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


strat_candles.__doc__ = """
Name:
    Strat Candles

Description:
    Distinguish range compression, expansion and directional displacement.

Sources:
    Color-Coded "The Strat" Candles by outlier1500, Pine v4, revision 238545 (MPL-2.0).
    https://www.tradingview.com/script/zrvwUpvo-Color-Coded-The-Strat-Candles/

Formula:
    Compare both extremes with lag bars ago after rounding prices to nine decimals. Ties and missing pairs
    have no classification.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Both extremes inside. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - lag (int): Delay in bars. Default is 1.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns strat_inside, strat_outside, strat_up, strat_down. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    strat_inside:
        Both extremes inside.
    strat_outside:
        Both extremes outside.
    strat_up:
        Higher high and higher low.
    strat_down:
        Lower high and lower low.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['strat_inside', 'strat_outside', 'strat_up', 'strat_down']] = bta.strat_candles(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.strat_candles(df['high'], df['low'])
    feature = result['strat_inside']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.strat_candles(lag=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("strat_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['strat_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(strat_candles)


if __name__ == "__main__":
    test()
