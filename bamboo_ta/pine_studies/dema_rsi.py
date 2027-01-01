"""Dema rsi on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema, strict_rsi
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dema_rsi(
    close: pd.Series,
    length: int = 21,
    window: int = 4,
    smooth: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth the close twice with an EMA before measuring Wilder RSI and its exponential signal. This uses a cascade rather than lag subtraction."""
    positive(length=length)
    positive(window=window)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    line = ema(ema(close, length), length)
    strength = strict_rsi(line, window)
    signal = ema(strength, smooth)
    table = pd.DataFrame(
        {"dema_rsi_line": line, "dema_rsi_strength": strength, "dema_rsi_signal": signal},
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


dema_rsi.__doc__ = """
Name:
    Dema Rsi

Description:
    Smooth the close twice with an EMA before measuring Wilder RSI and its exponential
    signal. This uses a cascade rather than lag subtraction.

Sources:
    DemaRSI by RicardoSantos, Pine v5, revision 196178 (MPL-2.0).
    https://www.tradingview.com/script/Ot69FFCn/

Formula:
    line = ema(ema(close, length), length)
    strength = strict_rsi(line, window)
    signal = ema(strength, smooth)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=0, strength=4, signal=4.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Smooth the close twice with an EMA before measuring Wilder RSI and its exponential
    signal. This uses a cascade rather than lag subtraction.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 21.
    - window (int): Window in bars. Positive integer. Default is 4.
    - smooth (int): Smooth in bars. Positive integer. Default is 4.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dema_rsi_line, dema_rsi_strength, dema_rsi_signal.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    dema_rsi_line:
        Current value of ema(ema(close, length), length).
    dema_rsi_strength:
        Current value of strict_rsi(line, window).
    dema_rsi_signal:
        Current value of ema(strength, smooth).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dema_rsi_line', 'dema_rsi_strength', 'dema_rsi_signal']] = bta.dema_rsi(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.dema_rsi(length=22, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dema_rsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dema_rsi)


if __name__ == "__main__":
    test()
