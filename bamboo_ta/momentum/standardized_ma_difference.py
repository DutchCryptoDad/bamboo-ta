"""Closed-bar calculation for archive study 19565."""

import pandas as pd

from bamboo_ta._pine_stats import ema, rank, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def standardized_ma_difference(
    close: pd.Series,
    fast: int = 21,
    slow: int = 55,
    lookback: int = 50,
    smoothing: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate standardized ma difference."""
    positive(fast=fast, slow=slow, lookback=lookback, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Price-relative EMA spread, historical percent rank and EMA of rank.
    sma_difference = 100 * ratio(ema(close, fast) - ema(close, slow), close)
    sma_rank = rank(sma_difference, lookback)
    sma_rank_ema = ema(sma_rank, smoothing)
    result = pd.DataFrame(
        {
            "sma_difference": sma_difference,
            "sma_rank": sma_rank,
            "sma_rank_ema": sma_rank_ema,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


standardized_ma_difference.__doc__ = """
Name:
    Standardized MA Difference

Description:
    Closed-bar outputs for Standardized MA Difference.
    First finite candle on the reference path (one-based):
    sma_difference=55, sma_rank=55, sma_rank_ema=74.

Sources:
    Zettt, Pine Script v5, archive 19565, revision 35379.
    https://github.com/Zettt/pinescripts/blob/f9d809012cdd12cde50c788a79f49cba76bbf533/Standardized%20MA%20Difference.pine

Formula:
    Price-relative EMA spread, historical percent rank and EMA of rank.

Availability:
    Leading missing rows on the default reference input: 54
    (sma_difference, sma_rank); 73 (sma_rank_ema). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read sma_difference alongside sma_rank on the same row. The individual fields are
    described below.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 21.
    - slow (int): Slow in bars. Default is 55.
    - lookback (int): Lookback in bars. Default is 50.
    - smoothing (int): Smoothing in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sma_difference, sma_rank, sma_rank_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sma_difference:
        Calculation in local variables: 100 * ratio(ema(close, fast) - ema(close, slow), close)
    sma_rank:
        Calculation in local variables: rank(sma_difference, lookback)
    sma_rank_ema:
        Calculation in local variables: ema(sma_rank, smoothing)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sma_difference', 'sma_rank', 'sma_rank_ema']
    df[columns] = bta.standardized_ma_difference(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.standardized_ma_difference(fast=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.standardized_ma_difference(df['close'])
    feature = result['sma_difference']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("standardized_ma_difference", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(standardized_ma_difference)


if __name__ == "__main__":
    test()
