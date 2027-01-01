"""Closed-candle Long Short Momentum calculation."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def long_short_momentum(
    close: pd.Series,
    long_length: int = 90,
    short_length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Contrast absolute price moves at long and short horizons."""
    positive(long_length=long_length, short_length=short_length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    long_move = close - close.shift(long_length)
    short_move = close - close.shift(short_length)
    spread = long_move - short_move
    result = pd.DataFrame(
        {"lsm_long_move": long_move, "lsm_short_move": short_move, "lsm_spread": spread},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


long_short_momentum.__doc__ = """
Name:
    Long Short Momentum

Description:
    Contrast absolute price moves at long and short horizons.

Sources:
    Long Short Momentum by frak_mat, Pine v5, revision 170521 (MPL-2.0).
    https://www.tradingview.com/script/2cWrGmqw/

Formula:
    long_move = close - close.shift(long_length)
    short_move = close - close.shift(short_length)
    spread = long_move - short_move

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: lsm_long_move=90, lsm_short_move=30, lsm_spread=90.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Contrast absolute price moves at long and short horizons. Read the current row before
    applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - long_length (int): Long length in bars. Default is 90.
    - short_length (int): Short length in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lsm_long_move, lsm_short_move, lsm_spread.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lsm_long_move:
        Value of long move on the current candle.
    lsm_short_move:
        Value of short move on the current candle.
    lsm_spread:
        Value of spread on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lsm_long_move', 'lsm_short_move', 'lsm_spread']] = bta.long_short_momentum(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.long_short_momentum(long_length=92, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("long_short_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(long_short_momentum)


if __name__ == "__main__":
    test()
