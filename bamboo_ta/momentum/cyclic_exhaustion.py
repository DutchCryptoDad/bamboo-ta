"""Closed-candle Cyclic Exhaustion calculation."""

import pandas as pd

from bamboo_ta._pine_series import since
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def cyclic_exhaustion(
    close: pd.Series,
    length: int = 9,
    secondary: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Repeat exhaustion markers at multiples of two run lengths against the close four bars ago."""
    positive(length=length, secondary=secondary)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    down = since(~(close < close.shift(4)))
    up = since(~(close > close.shift(4)))
    buy = (down > 0) & (down % length == 0)
    sell = (up > 0) & (up % length == 0)
    buy_second = (down > 0) & (down % secondary == 0)
    sell_second = (up > 0) & (up % secondary == 0)
    result = pd.DataFrame(
        {
            "cyex_buy": buy.astype(int),
            "cyex_sell": sell.astype(int),
            "cyex_buy_second": buy_second.astype(int),
            "cyex_sell_second": sell_second.astype(int),
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


cyclic_exhaustion.__doc__ = """
Name:
    Cyclic Exhaustion

Description:
    Repeat exhaustion markers at multiples of two run lengths against the close four bars ago.

Sources:
    Exhaustion Signal by ChartingCycles, Pine v5, revision 989 (MPL-2.0).
    https://www.tradingview.com/script/VFjyDUJx/

Formula:
    down = since(~(close < close.shift(4)))
    up = since(~(close > close.shift(4)))
    buy = (down > 0) & (down % length == 0)
    sell = (up > 0) & (up % length == 0)
    buy_second = (down > 0) & (down % secondary == 0)
    sell_second = (up > 0) & (up % secondary == 0)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: cyex_buy=0, cyex_sell=0, cyex_buy_second=0, cyex_sell_second=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Repeat exhaustion markers at multiples of two run lengths against the close four bars ago.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 9.
    - secondary (int): Secondary in bars. Default is 12.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cyex_buy, cyex_sell, cyex_buy_second, cyex_sell_second.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    cyex_buy:
        Event flag for buy (1 when true, otherwise 0).
    cyex_sell:
        Event flag for sell (1 when true, otherwise 0).
    cyex_buy_second:
        Event flag for buy second (1 when true, otherwise 0).
    cyex_sell_second:
        Event flag for sell second (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cyex_buy', 'cyex_sell', 'cyex_buy_second', 'cyex_sell_second']] = bta.cyclic_exhaustion(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.cyclic_exhaustion(length=11, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cyclic_exhaustion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cyclic_exhaustion)


if __name__ == "__main__":
    test()
