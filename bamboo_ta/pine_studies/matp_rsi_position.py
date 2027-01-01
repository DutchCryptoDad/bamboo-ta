"""Matp rsi position on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def matp_rsi_position(
    open_: pd.Series,
    close: pd.Series,
    length: int = 14,
    fast: int = 8,
    slow: int = 18,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Position the candle body midpoint two percent above or below itself by RSI direction and track the fast EMA pair."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = rsi(close, length)
    position = (open_ + close) / 2 * choose(strength > 50, 0.98, 1.02)
    quick = ema(close, fast)
    signal = ema(close, slow)
    table = pd.DataFrame(
        {
            "matp_rsi_position_position": position,
            "matp_rsi_position_quick": quick,
            "matp_rsi_position_signal": signal,
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


matp_rsi_position.__doc__ = """
Name:
    Matp Rsi Position

Description:
    Position the candle body midpoint two percent above or below itself by RSI direction
    and track the fast EMA pair.

Sources:
    MATP, Moving Average Trend predictor by gopalakrishnan.rp, Pine v4, revision 168192 (MPL-2.0).
    https://www.tradingview.com/script/0czyAhEz/

Formula:
    strength = rsi(close, length)
    position = (open_ + close) / 2 * choose(strength > 50, 0.98, 1.02)
    quick = ema(close, fast)
    signal = ema(close, slow)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    position=0, quick=0, signal=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Position the candle body midpoint two percent above or below itself by RSI direction
    and track the fast EMA pair.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - fast (int): Fast in bars. Positive integer. Default is 8.
    - slow (int): Slow in bars. Positive integer. Default is 18.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns matp_rsi_position_position, matp_rsi_position_quick, matp_rsi_position_signal.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    matp_rsi_position_position:
        Current value of (open_ + close) / 2 * choose(strength > 50, 0.98, 1.02).
    matp_rsi_position_quick:
        Current value of ema(close, fast).
    matp_rsi_position_signal:
        Current value of ema(close, slow).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['matp_rsi_position_position', 'matp_rsi_position_quick', 'matp_rsi_position_signal']] = bta.matp_rsi_position(df['open'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.matp_rsi_position(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("matp_rsi_position", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(matp_rsi_position)


if __name__ == "__main__":
    test()
