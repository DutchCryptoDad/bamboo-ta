"""Compact range breakout on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def compact_range_breakout(
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    compression: float = 0.2,
    multiplier: float = 1.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Require a new closing high in a compact price range and a volume increase relative to the previous candle."""
    positive(length=length)
    bounded(compression, 0)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            close,
            volume,
        )
    ):
        return None
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(close, length)
    floor = lowest(close, length)
    width = ratio(peak - floor, peak)
    buy = (close >= peak) & (width <= compression) & (volume >= multiplier * lag(volume))
    table = pd.DataFrame(
        {
            "compact_range_breakout_peak": peak,
            "compact_range_breakout_floor": floor,
            "compact_range_breakout_width": width,
            "compact_range_breakout_buy": buy.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


compact_range_breakout.__doc__ = """
Name:
    Compact Range Breakout

Description:
    Require a new closing high in a compact price range and a volume increase relative
    to the previous candle.

Sources:
    breakout in X days by kei525dow, Pine v4, revision 203707 (MPL-2.0).
    https://www.tradingview.com/script/VNwEpwde/

Formula:
    peak = highest(close, length)
    floor = lowest(close, length)
    width = ratio(peak - floor, peak)
    buy = (close >= peak) & (width <= compression) & (volume >= multiplier *
    lag(volume))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=0, floor=0, width=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Require a new closing high in a compact price range and a volume increase relative
    to the previous candle.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - compression (float): Nonnegative compression. Default is 0.2.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 1.1.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns compact_range_breakout_peak, compact_range_breakout_floor, compact_range_breakout_width, compact_range_breakout_buy.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    compact_range_breakout_peak:
        Current value of highest(close, length).
    compact_range_breakout_floor:
        Current value of lowest(close, length).
    compact_range_breakout_width:
        Current value of ratio(peak - floor, peak).
    compact_range_breakout_buy:
        1 when true, otherwise 0. (close >= peak) & (width <= compression) & (volume
        >= multiplier * lag(volume)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['compact_range_breakout_peak', 'compact_range_breakout_floor', 'compact_range_breakout_width', 'compact_range_breakout_buy']] = bta.compact_range_breakout(df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.compact_range_breakout(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("compact_range_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(compact_range_breakout)


if __name__ == "__main__":
    test()
