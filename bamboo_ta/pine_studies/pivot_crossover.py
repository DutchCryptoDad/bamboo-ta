"""Pivot crossover on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def pivot_crossover(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    lag_bars: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the current typical price with two prior pivots without shifting the event backward."""
    positive(lag_bars=lag_bars)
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
    pivot = (high + low + close) / 3
    prior = lag(pivot, lag_bars)
    older = lag(prior, lag_bars)
    rise = cross_up(pivot - prior)
    fall = cross_up(prior - pivot)
    table = pd.DataFrame(
        {
            "pivot_pair_pivot": pivot,
            "pivot_pair_prior": prior,
            "pivot_pair_older": older,
            "pivot_crossover_rise": rise.astype(int),
            "pivot_crossover_fall": fall.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


pivot_crossover.__doc__ = """
Name:
    Pivot Crossover

Description:
    Compare the current typical price with two prior pivots without shifting the event
    backward.

Sources:
    Pivot Crossover by aksharmty, Pine v4, revision 5610 (MPL-2.0).
    https://www.tradingview.com/script/Wp2Qekxz-Pivot-Crossover/

Formula:
    pivot = (high + low + close) / 3
    prior = lag(pivot, lag_bars)
    older = lag(prior, lag_bars)
    rise = cross_up(pivot - prior)
    fall = cross_up(prior - pivot)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    pivot=0, prior=1, older=2.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare the current typical price with two prior pivots without shifting the event
    backward.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pivot_pair_pivot, pivot_pair_prior, pivot_pair_older, pivot_crossover_rise, pivot_crossover_fall.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    pivot_pair_pivot:
        Current value of (high + low + close) / 3.
    pivot_pair_prior:
        Current value of lag(pivot, lag_bars).
    pivot_pair_older:
        Current value of lag(prior, lag_bars).
    pivot_crossover_rise:
        1 when true, otherwise 0. cross_up(pivot - prior).
    pivot_crossover_fall:
        1 when true, otherwise 0. cross_up(prior - pivot).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['pivot_pair_pivot', 'pivot_pair_prior', 'pivot_pair_older', 'pivot_crossover_rise', 'pivot_crossover_fall']] = bta.pivot_crossover(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.pivot_crossover(lag_bars=2, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pivot_crossover", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(pivot_crossover)


if __name__ == "__main__":
    test()
