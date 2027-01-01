"""Closed-candle Triple Momentum calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def triple_momentum(
    close: pd.Series,
    fast: int = 5,
    medium: int = 15,
    slow: int = 25,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Sum three percentage rates and flag crossings above four and below minus one."""
    positive(fast=fast, medium=medium, slow=slow)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    value = roc(close, fast) + roc(close, medium) + roc(close, slow)
    bull = cross_up(value - 4)
    bear = cross_down(value + 1)
    result = pd.DataFrame(
        {"trmom_value": value, "trmom_bull": bull.astype(int), "trmom_bear": bear.astype(int)},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


triple_momentum.__doc__ = """
Name:
    Triple Momentum

Description:
    Sum three percentage rates and flag crossings above four and below minus one.

Sources:
    Triple Momentum by ceyhun, Pine v4, revision 170555 (MPL-2.0).
    https://www.tradingview.com/script/2dqImalg/

Formula:
    value = roc(close, fast) + roc(close, medium) + roc(close, slow)
    bull = cross_up(value - 4)
    bear = cross_down(value + 1)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: trmom_value=25, trmom_bull=0, trmom_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Sum three percentage rates and flag crossings above four and below minus one. Read the
    current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 5.
    - medium (int): Medium in bars. Default is 15.
    - slow (int): Slow in bars. Default is 25.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trmom_value, trmom_bull, trmom_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    trmom_value:
        Value of value on the current candle.
    trmom_bull:
        Event flag for bull (1 when true, otherwise 0).
    trmom_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trmom_value', 'trmom_bull', 'trmom_bear']] = bta.triple_momentum(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.triple_momentum(fast=6, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("triple_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(triple_momentum)


if __name__ == "__main__":
    test()
