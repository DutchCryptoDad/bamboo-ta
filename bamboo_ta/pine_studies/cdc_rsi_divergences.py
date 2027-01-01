"""Cdc rsi divergences on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import at_event, is_pivot, lag, top_level
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def cdc_rsi_divergences(
    close: pd.Series,
    depth: int = 5,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Match confirmed closing pivots to RSI at the pivot candle. Require prior RSI beyond 30 or 70 and report divergence only at confirmation."""
    positive(depth=depth)
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = lag(rsi(close, length), depth)
    peak = top_level(close, depth)
    floor = -top_level(-close, depth)
    high_rsi = at_event(strength, is_pivot(close, depth))
    low_rsi = at_event(strength, is_pivot(-close, depth))
    higher = peak > lag(peak)
    lower = floor < lag(floor)
    bull = lower & (lag(low_rsi) < 30) & (low_rsi > lag(low_rsi))
    bear = higher & (lag(high_rsi) > 70) & (high_rsi < lag(high_rsi))
    table = pd.DataFrame(
        {
            "cdc_rsi_divergences_peak": peak,
            "cdc_rsi_divergences_floor": floor,
            "cdc_rsi_divergences_higher": higher.astype(int),
            "cdc_rsi_divergences_lower": lower.astype(int),
            "cdc_rsi_divergences_bull": bull.astype(int),
            "cdc_rsi_divergences_bear": bear.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


cdc_rsi_divergences.__doc__ = """
Name:
    Cdc Rsi Divergences

Description:
    Match confirmed closing pivots to RSI at the pivot candle. Require prior RSI beyond
    30 or 70 and report divergence only at confirmation.

Sources:
    CDC Divergences by piriya33, Pine v4, revision 5426 (MPL-2.0).
    https://www.tradingview.com/script/Sj4c6PLq-CDC-Divergences/

Formula:
    strength = lag(rsi(close, length), depth)
    peak = top_level(close, depth)
    floor = -top_level(-close, depth)
    high_rsi = at_event(strength, is_pivot(close, depth))
    low_rsi = at_event(strength, is_pivot(-close, depth))
    higher = peak > lag(peak)
    lower = floor < lag(floor)
    bull = lower & (lag(low_rsi) < 30) & (low_rsi > lag(low_rsi))
    bear = higher & (lag(high_rsi) > 70) & (high_rsi < lag(high_rsi))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    peak=14, floor=31.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Match confirmed closing pivots to RSI at the pivot candle. Require prior RSI beyond
    30 or 70 and report divergence only at confirmation.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - depth (int): Depth in bars. Positive integer. Default is 5.
    - length (int): Length in bars. Positive integer. Default is 14.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cdc_rsi_divergences_peak, cdc_rsi_divergences_floor, cdc_rsi_divergences_higher, cdc_rsi_divergences_lower, cdc_rsi_divergences_bull, cdc_rsi_divergences_bear.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    cdc_rsi_divergences_peak:
        Current value of top_level(close, depth).
    cdc_rsi_divergences_floor:
        Current value of -top_level(-close, depth).
    cdc_rsi_divergences_higher:
        1 when true, otherwise 0. peak > lag(peak).
    cdc_rsi_divergences_lower:
        1 when true, otherwise 0. floor < lag(floor).
    cdc_rsi_divergences_bull:
        1 when true, otherwise 0. lower & (lag(low_rsi) < 30) & (low_rsi >
        lag(low_rsi)).
    cdc_rsi_divergences_bear:
        1 when true, otherwise 0. higher & (lag(high_rsi) > 70) & (high_rsi <
        lag(high_rsi)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cdc_rsi_divergences_peak', 'cdc_rsi_divergences_floor', 'cdc_rsi_divergences_higher', 'cdc_rsi_divergences_lower', 'cdc_rsi_divergences_bull', 'cdc_rsi_divergences_bear']] = bta.cdc_rsi_divergences(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.cdc_rsi_divergences(depth=6, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cdc_rsi_divergences", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cdc_rsi_divergences)


if __name__ == "__main__":
    test()
