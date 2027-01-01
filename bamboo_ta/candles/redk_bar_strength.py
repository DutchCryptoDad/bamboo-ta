"""Closed-candle Redk Bar Strength calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose, stable_position, true_span
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import rescale
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def redk_bar_strength(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate the eight directional bar scores for location, body, two-bar movement, true range and volume. Treat relative body spreads up to 1e-9 as flat. Exclude custom table weights."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    spread = high - low
    body = abs(close - open_)
    shift = abs(close - close.shift())
    two = highest(high, 2) - lowest(low, 2)
    side = choose(close >= open_, 1, -1)
    direction = choose(close >= close.shift(), 1, -1)
    power = ratio(body, spread).fillna(0.0)
    position = 200 * ratio(close - low, spread) - 100
    balance = 100 * side * power
    relative = 100 * side * stable_position(power, length)
    position_two = 200 * ratio(close - lowest(low, 2), two) - 100
    move = 100 * direction * ratio(shift, two)
    relative_move = 100 * direction * rescale(shift, length)
    range_score = 100 * side * rescale(true_span(high, low, close), length)
    volume_score = 100 * side * rescale(volume, length).fillna(0.0)
    result = pd.DataFrame(
        {
            "rbs_position": position,
            "rbs_balance": balance,
            "rbs_relative": relative,
            "rbs_position_two": position_two,
            "rbs_move": move,
            "rbs_relative_move": relative_move,
            "rbs_range_score": range_score,
            "rbs_volume_score": volume_score,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


redk_bar_strength.__doc__ = """
Name:
    Redk Bar Strength

Description:
    Separate the eight directional bar scores for location, body, two-bar movement, true range
    and volume. Treat relative body spreads up to 1e-9 as flat. Exclude custom table weights.

Sources:
    RedK Bar Strength Inspector / Bar Strength Index (BSI) by RedKTrader, Pine v4, revision 183226 (MPL-2.0).
    https://www.tradingview.com/script/DkoUIJu4/

Formula:
    spread = high - low
    body = abs(close - open_)
    shift = abs(close - close.shift())
    two = highest(high, 2) - lowest(low, 2)
    side = choose(close >= open_, 1, -1)
    direction = choose(close >= close.shift(), 1, -1)
    power = ratio(body, spread).fillna(0.0)
    position = 200 * ratio(close - low, spread) - 100
    balance = 100 * side * power
    relative = 100 * side * stable_position(power, length)
    position_two = 200 * ratio(close - lowest(low, 2), two) - 100
    move = 100 * direction * ratio(shift, two)
    relative_move = 100 * direction * rescale(shift, length)
    range_score = 100 * side * rescale(true_span(high, low, close), length)
    volume_score = 100 * side * rescale(volume, length).fillna(0.0)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rbs_position=0, rbs_balance=0, rbs_relative=1, rbs_position_two=0, rbs_move=1, rbs_relative_move=2, rbs_range_score=1, rbs_volume_score=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Separate the eight directional bar scores for location, body, two-bar movement, true range
    and volume. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rbs_position, rbs_balance, rbs_relative, rbs_position_two, rbs_move, rbs_relative_move, rbs_range_score, rbs_volume_score.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rbs_position:
        Value of position on the current candle.
    rbs_balance:
        Value of balance on the current candle.
    rbs_relative:
        Value of relative on the current candle.
    rbs_position_two:
        Value of position two on the current candle.
    rbs_move:
        Value of move on the current candle.
    rbs_relative_move:
        Value of relative move on the current candle.
    rbs_range_score:
        Value of range score on the current candle.
    rbs_volume_score:
        Value of volume score on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rbs_position', 'rbs_balance', 'rbs_relative', 'rbs_position_two', 'rbs_move', 'rbs_relative_move', 'rbs_range_score', 'rbs_volume_score']] = bta.redk_bar_strength(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.redk_bar_strength(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("redk_bar_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(redk_bar_strength)


if __name__ == "__main__":
    test()
