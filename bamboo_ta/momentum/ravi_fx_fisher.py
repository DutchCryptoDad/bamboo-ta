"""Closed-bar calculation for archive study 3909."""
import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio, weighted
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def ravi_fx_fisher(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    fast: int = 4,
    slow: int = 49,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate ravi fx fisher."""
    positive(fast=fast, slow=slow)
    if any(verify_series(x, 1) is None for x in (high, low, close,)):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    base = weighted(close, slow)
    spread = ratio(weighted(close, fast) - base, base)
    ravi_fisher = np.tanh(100 * spread * ratio(chart_atr(high, low, close, fast), chart_atr(high, low, close, slow)))
    result = pd.DataFrame({
        "ravi_fisher": ravi_fisher,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


ravi_fx_fisher.__doc__ = """
Name:
    Ravi Fx Fisher

Description:
    Closed-bar outputs for RAVI FX Fisher [Loxx].
    First finite candle on the reference path (one-based):
    ravi_fisher=49.

Sources:
    loxx, Pine Script v5, archive 3909, revision 3922.
    https://www.tradingview.com/script/jV9rqvC9-RAVI-FX-Fisher-Loxx/

Formula:
    Hyperbolic tangent of percentage WMA spread scaled by fast to slow ATR.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Default is 4.
    - slow (int): Slow in bars. Default is 49.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ravi_fisher.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['ravi_fisher']
    df[columns] = bta.ravi_fx_fisher(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.ravi_fx_fisher(fast=6, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(ravi_fx_fisher)


if __name__ == "__main__":
    test()
