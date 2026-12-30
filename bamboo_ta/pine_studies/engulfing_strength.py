"""Engulfing strength on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def engulfing_strength(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Grade engulfing reversals by penetration of prior wicks and opening gaps, on the matching side of the EMA. This profile covers strengths one through three."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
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
    # Resolve trailing windows before shifting or filling the finished table.
    basis = seeded_ema(close, length)
    bull = (
        (lag(close) < lag(open_))
        & (open_ <= lag(close))
        & (close > lag(open_))
        & (open_ > basis)
        & (close > basis)
    )
    bear = (
        (lag(close) > lag(open_))
        & (open_ >= lag(close))
        & (close < lag(open_))
        & (open_ < basis)
        & (close < basis)
    )
    positive_grade = choose(
        bull,
        choose(
            close < lag(high), 1, choose(close > lag(high), choose(open_ == lag(close), 2, 3), 0)
        ),
        0,
    )
    negative = choose(
        bear,
        choose(close > lag(low), 1, choose(close < lag(low), choose(open_ == lag(close), 2, 3), 0)),
        0,
    )
    grade = positive_grade - negative
    table = pd.DataFrame(
        {"engulfing_strength_basis": basis, "engulfing_strength_grade": grade.astype(int)},
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


engulfing_strength.__doc__ = """
Name:
    Engulfing Strength

Description:
    Grade engulfing reversals by penetration of prior wicks and opening gaps, on the
    matching side of the EMA. This profile covers strengths one through three.

Sources:
    B&B Engulfing {LT_LB} by LuTrader_LB, Pine v6, revision 218481 (MPL-2.0).
    https://www.tradingview.com/script/iJYntyAL/

Formula:
    basis = seeded_ema(close, length)
    bull = (lag(close) < lag(open_)) & (open_ <= lag(close)) & (close > lag(open_)) &
    (open_ > basis) & (close > basis)
    bear = (lag(close) > lag(open_)) & (open_ >= lag(close)) & (close < lag(open_)) &
    (open_ < basis) & (close < basis)
    positive_grade = choose(bull, choose(close < lag(high), 1, choose(close > lag(high),
    choose(open_ == lag(close), 2, 3), 0)), 0)
    negative = choose(bear, choose(close > lag(low), 1, choose(close < lag(low),
    choose(open_ == lag(close), 2, 3), 0)), 0)
    grade = positive_grade - negative

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    basis=199.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Grade engulfing reversals by penetration of prior wicks and opening gaps, on the
    matching side of the EMA. This profile covers strengths one through three.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 200.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns engulfing_strength_basis, engulfing_strength_grade.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    engulfing_strength_basis:
        Current value of seeded_ema(close, length).
    engulfing_strength_grade:
        1 when true, otherwise 0. positive_grade - negative.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['engulfing_strength_basis', 'engulfing_strength_grade']] = bta.engulfing_strength(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.engulfing_strength(length=201, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("engulfing_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(engulfing_strength)


if __name__ == "__main__":
    test()
