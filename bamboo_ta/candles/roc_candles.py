"""Closed-candle Roc Candles calculation."""

import pandas as pd

from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def roc_candles(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compute percentage change of each OHLC input against its own lag. These four rates need not form a price candle."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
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
    opening = roc(open_, length)
    peak = roc(high, length)
    floor = roc(low, length)
    settlement = roc(close, length)
    result = pd.DataFrame(
        {
            "rocc_opening": opening,
            "rocc_peak": peak,
            "rocc_floor": floor,
            "rocc_settlement": settlement,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


roc_candles.__doc__ = """
Name:
    Roc Candles

Description:
    Compute percentage change of each OHLC input against its own lag. These four rates need
    not form a price candle.

Sources:
    SMU ROC Candles by stockmarketupdate, Pine v4, revision 187490 (MPL-2.0).
    https://www.tradingview.com/script/HRHb3xtd/

Formula:
    opening = roc(open_, length)
    peak = roc(high, length)
    floor = roc(low, length)
    settlement = roc(close, length)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rocc_opening=2, rocc_peak=2, rocc_floor=2, rocc_settlement=2.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compute percentage change of each OHLC input against its own lag. Read the current row
    before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rocc_opening, rocc_peak, rocc_floor, rocc_settlement.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rocc_opening:
        Value of opening on the current candle.
    rocc_peak:
        Value of peak on the current candle.
    rocc_floor:
        Value of floor on the current candle.
    rocc_settlement:
        Value of settlement on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rocc_opening', 'rocc_peak', 'rocc_floor', 'rocc_settlement']] = bta.roc_candles(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.roc_candles(length=3, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("roc_candles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(roc_candles)


if __name__ == "__main__":
    test()
