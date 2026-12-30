"""Closed-candle Engulfing Sweeps calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def engulfing_sweeps(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Flag a range sweep with a close beyond the prior open. The two sides are independent."""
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
    bull = (low < lowest(low.shift(), length)) & (close > open_.shift())
    bear = (high > highest(high.shift(), length)) & (close < open_.shift())
    result = pd.DataFrame(
        {"ens_bull": bull.astype(int), "ens_bear": bear.astype(int)}, index=open_.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


engulfing_sweeps.__doc__ = """
Name:
    Engulfing Sweeps

Description:
    Flag a range sweep with a close beyond the prior open. The two sides are independent.

Sources:
    Engulfing Sweeps - Milana Trades by MilanaArsenovna, Pine v6, revision 179731 (MPL-2.0).
    https://www.tradingview.com/script/AhnChvgL/

Formula:
    bull = (low < lowest(low.shift(), length)) & (close > open_.shift())
    bear = (high > highest(high.shift(), length)) & (close < open_.shift())

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: ens_bull=0, ens_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Flag a range sweep with a close beyond the prior open. Read the current row before
    applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ens_bull, ens_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    ens_bull:
        Event flag for bull (1 when true, otherwise 0).
    ens_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['ens_bull', 'ens_bear']] = bta.engulfing_sweeps(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.engulfing_sweeps(length=2, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("engulfing_sweeps", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(engulfing_sweeps)


if __name__ == "__main__":
    test()
