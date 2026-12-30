"""Jxmodi cross on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def jxmodi_cross(
    close: pd.Series,
    length: int = 15,
    smooth: int = 43,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Apply strict RSI versus moving average crossings. Ties on the preceding bar cannot generate a signal."""
    positive(length=length)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = rsi(close, length)
    signal = mean(strength, smooth)
    diff = rounded(strength - signal, 9)
    buy = (lag(diff) < 0) & (diff > 0)
    sell = (lag(diff) > 0) & (diff < 0)
    table = pd.DataFrame(
        {
            "jxmodi_strength": strength,
            "jxmodi_signal": signal,
            "jxmodi_cross_buy": buy.astype(int),
            "jxmodi_cross_sell": sell.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


jxmodi_cross.__doc__ = """
Name:
    Jxmodi Cross

Description:
    Apply strict RSI versus moving average crossings. Ties on the preceding bar cannot
    generate a signal.

Sources:
    Intraday JXMODI Cross by jxmodi, Pine v4, revision 4654 (MPL-2.0).
    https://www.tradingview.com/script/fg6TiTem-Intraday-JXMODI-Cross/

Formula:
    strength = rsi(close, length)
    signal = mean(strength, smooth)
    diff = rounded(strength - signal, 9)
    buy = (lag(diff) < 0) & (diff > 0)
    sell = (lag(diff) > 0) & (diff < 0)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    strength=15, signal=57.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Apply strict RSI versus moving average crossings. Ties on the preceding bar cannot
    generate a signal.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 15.
    - smooth (int): Smooth in bars. Positive integer. Default is 43.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns jxmodi_strength, jxmodi_signal, jxmodi_cross_buy, jxmodi_cross_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    jxmodi_strength:
        Current value of rsi(close, length).
    jxmodi_signal:
        Current value of mean(strength, smooth).
    jxmodi_cross_buy:
        1 when true, otherwise 0. (lag(diff) < 0) & (diff > 0).
    jxmodi_cross_sell:
        1 when true, otherwise 0. (lag(diff) > 0) & (diff < 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['jxmodi_strength', 'jxmodi_signal', 'jxmodi_cross_buy', 'jxmodi_cross_sell']] = bta.jxmodi_cross(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.jxmodi_cross(length=16, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jxmodi_cross", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(jxmodi_cross)


if __name__ == "__main__":
    test()
