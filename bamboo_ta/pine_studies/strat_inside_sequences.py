"""Strat inside sequences on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, prior
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def strat_inside_sequences(
    high: pd.Series,
    low: pd.Series,
    lag_bars: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Classify inside, directional and outside ranges. Mark each sequence when the second inside bar condition is knowable."""
    positive(lag_bars=lag_bars)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    above = high > lag(high, lag_bars)
    below = low < lag(low, lag_bars)
    inside = (high < lag(high, lag_bars)) & (low > lag(low, lag_bars))
    outside = above & below
    directional = above & (low >= lag(low, lag_bars)) | below & (high <= lag(high, lag_bars))
    three_one = inside & prior(outside)
    two_one = inside & prior(directional)
    one_one = inside & prior(inside)
    table = pd.DataFrame(
        {
            "strat_inside_sequences_inside": inside.astype(int),
            "strat_inside_sequences_directional": directional.astype(int),
            "strat_inside_sequences_outside": outside.astype(int),
            "strat_inside_sequences_three_one": three_one.astype(int),
            "strat_inside_sequences_two_one": two_one.astype(int),
            "strat_inside_sequences_one_one": one_one.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


strat_inside_sequences.__doc__ = """
Name:
    Strat Inside Sequences

Description:
    Classify inside, directional and outside ranges. Mark each sequence when the second
    inside bar condition is knowable.

Sources:
    The STRAT Patterns Alert by nisan83, Pine v6, revision 189959 (MPL-2.0).
    https://www.tradingview.com/script/JaNzfkQX/

Formula:
    above = high > lag(high, lag_bars)
    below = low < lag(low, lag_bars)
    inside = (high < lag(high, lag_bars)) & (low > lag(low, lag_bars))
    outside = above & below
    directional = above & (low >= lag(low, lag_bars)) | below & (high <= lag(high,
    lag_bars))
    three_one = inside & prior(outside)
    two_one = inside & prior(directional)
    one_one = inside & prior(inside)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    Boolean tests start false when required history is absent.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Classify inside, directional and outside ranges. Mark each sequence when the second
    inside bar condition is knowable.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns strat_inside_sequences_inside, strat_inside_sequences_directional, strat_inside_sequences_outside, strat_inside_sequences_three_one, strat_inside_sequences_two_one, strat_inside_sequences_one_one.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    strat_inside_sequences_inside:
        1 when true, otherwise 0. (high < lag(high, lag_bars)) & (low > lag(low,
        lag_bars)).
    strat_inside_sequences_directional:
        1 when true, otherwise 0. above & (low >= lag(low, lag_bars)) | below &
        (high <= lag(high, lag_bars)).
    strat_inside_sequences_outside:
        1 when true, otherwise 0. above & below.
    strat_inside_sequences_three_one:
        1 when true, otherwise 0. inside & prior(outside).
    strat_inside_sequences_two_one:
        1 when true, otherwise 0. inside & prior(directional).
    strat_inside_sequences_one_one:
        1 when true, otherwise 0. inside & prior(inside).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['strat_inside_sequences_inside', 'strat_inside_sequences_directional', 'strat_inside_sequences_outside', 'strat_inside_sequences_three_one', 'strat_inside_sequences_two_one', 'strat_inside_sequences_one_one']] = bta.strat_inside_sequences(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.strat_inside_sequences(lag_bars=2, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("strat_inside_sequences", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(strat_inside_sequences)


if __name__ == "__main__":
    test()
