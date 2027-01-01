"""Three four bar plays on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.pine_studies._windows import lag, prior
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def three_four_bar_plays(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    atr_length: int = 1000,
    length: int = 30,
    multiplier: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a large ATR breakout, one or two compact pauses and a confirming high and close. The source compares highs on both sides."""
    positive(atr_length=atr_length)
    positive(length=length)
    bounded(multiplier, 0)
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
    size = high - low
    large = (size > multiplier * chart_atr(high, low, close, atr_length)) & (
        abs(open_ - close) >= size * 0.7
    )
    up = large & (close > lag(highest(high, length)))
    down = large & (close < lag(lowest(low, length)))
    pause_up = (
        (size < lag(size) / 2) & (low > lag(close - size / 2)) & (close <= lag(close + 0.1 * size))
    )
    pause_down = (
        (size < lag(size) / 2) & (high < lag(close + size / 2)) & (close >= lag(close - 0.1 * size))
    )
    extra_up = (
        (size < lag(size, 2) / 2)
        & (low > lag(close - size / 2, 2))
        & (close <= lag(close + 0.1 * size, 2))
    )
    extra_down = (
        (size < lag(size, 2) / 2)
        & (high < lag(close + size / 2, 2))
        & (close >= lag(close - 0.1 * size, 2))
    )
    confirm_up = (close > lag(highest(close, 2))) & (high > lag(highest(high, 2)))
    confirm_down = (close < lag(lowest(close, 2))) & (high < lag(lowest(high, 2)))
    bull_three = prior(up, 2) & prior(pause_up) & confirm_up
    bear_three = prior(down, 2) & prior(pause_down) & confirm_down
    bull_four = (
        prior(up, 3)
        & prior(pause_up, 2)
        & prior(extra_up)
        & confirm_up
        & (close > lag(close, 3))
        & (high > lag(high, 3))
    )
    bear_four = (
        prior(down, 3)
        & prior(pause_down, 2)
        & prior(extra_down)
        & confirm_down
        & (close < lag(close, 3))
        & (high < lag(high, 3))
    )
    table = pd.DataFrame(
        {
            "three_four_bar_plays_large": large.astype(int),
            "three_four_bar_plays_bull_three": bull_three.astype(int),
            "three_four_bar_plays_bear_three": bear_three.astype(int),
            "three_four_bar_plays_bull_four": bull_four.astype(int),
            "three_four_bar_plays_bear_four": bear_four.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


three_four_bar_plays.__doc__ = """
Name:
    Three Four Bar Plays

Description:
    Require a large ATR breakout, one or two compact pauses and a confirming high and
    close. The source compares highs on both sides.

Sources:
    Three (3)-Bar and Four (4)-Bar Plays by tormunddookie, Pine v4, revision 228406 (MPL-2.0).
    https://www.tradingview.com/script/qvNabzQT/

Formula:
    size = high - low
    large = (size > multiplier * chart_atr(high, low, close, atr_length)) & (abs(open_ -
    close) >= size * 0.7)
    up = large & (close > lag(highest(high, length)))
    down = large & (close < lag(lowest(low, length)))
    pause_up = (size < lag(size) / 2) & (low > lag(close - size / 2)) & (close <=
    lag(close + 0.1 * size))
    pause_down = (size < lag(size) / 2) & (high < lag(close + size / 2)) & (close >=
    lag(close - 0.1 * size))
    extra_up = (size < lag(size, 2) / 2) & (low > lag(close - size / 2, 2)) & (close <=
    lag(close + 0.1 * size, 2))
    extra_down = (size < lag(size, 2) / 2) & (high < lag(close + size / 2, 2)) & (close
    >= lag(close - 0.1 * size, 2))
    confirm_up = (close > lag(highest(close, 2))) & (high > lag(highest(high, 2)))
    confirm_down = (close < lag(lowest(close, 2))) & (high < lag(lowest(high, 2)))
    bull_three = prior(up, 2) & prior(pause_up) & confirm_up
    bear_three = prior(down, 2) & prior(pause_down) & confirm_down
    bull_four = prior(up, 3) & prior(pause_up, 2) & prior(extra_up) & confirm_up &
    (close > lag(close, 3)) & (high > lag(high, 3))
    bear_four = prior(down, 3) & prior(pause_down, 2) & prior(extra_down) & confirm_down
    & (close < lag(close, 3)) & (high < lag(high, 3))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    Boolean tests start false when required history is absent.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require a large ATR breakout, one or two compact pauses and a confirming high and
    close. The source compares highs on both sides.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - atr_length (int): Atr length in bars. Positive integer. Default is 1000.
    - length (int): Length in bars. Positive integer. Default is 30.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.5.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns three_four_bar_plays_large, three_four_bar_plays_bull_three, three_four_bar_plays_bear_three, three_four_bar_plays_bull_four, three_four_bar_plays_bear_four.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    three_four_bar_plays_large:
        1 when true, otherwise 0. (size > multiplier * chart_atr(high, low, close,
        atr_length)) & (abs(open_ - close) >= size * 0.7).
    three_four_bar_plays_bull_three:
        1 when true, otherwise 0. prior(up, 2) & prior(pause_up) & confirm_up.
    three_four_bar_plays_bear_three:
        1 when true, otherwise 0. prior(down, 2) & prior(pause_down) & confirm_down.
    three_four_bar_plays_bull_four:
        1 when true, otherwise 0. prior(up, 3) & prior(pause_up, 2) &
        prior(extra_up) & confirm_up & (close > lag(close, 3)) & (high > lag(high,
        3)).
    three_four_bar_plays_bear_four:
        1 when true, otherwise 0. prior(down, 3) & prior(pause_down, 2) &
        prior(extra_down) & confirm_down & (close < lag(close, 3)) & (high <
        lag(high, 3)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['three_four_bar_plays_large', 'three_four_bar_plays_bull_three', 'three_four_bar_plays_bear_three', 'three_four_bar_plays_bull_four', 'three_four_bar_plays_bear_four']] = bta.three_four_bar_plays(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.three_four_bar_plays(atr_length=1001, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("three_four_bar_plays", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(three_four_bar_plays)


if __name__ == "__main__":
    test()
