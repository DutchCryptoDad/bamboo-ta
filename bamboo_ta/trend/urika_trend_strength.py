"""Closed-bar Urika Trend Strength calculation for Expansion 004."""
import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean, cross_up, cross_down
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def urika_trend_strength(
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    bounded(multiplier, np.finfo(float).tiny)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    _base = mean(close, length)
    _width = multiplier * deviation(close, length)
    uts_strength = ratio((close - _base).abs(), _width)
    uts_short = ratio((close - (_base + _width)).abs(), _width)
    uts_long = ratio((close - (_base - _width)).abs(), _width)
    uts_buy = cross_up(uts_long - uts_short).astype(int)
    uts_sell = cross_down(uts_long - uts_short).astype(int)
    result = pd.DataFrame({
        "uts_strength": uts_strength,
        "uts_short": uts_short,
        "uts_long": uts_long,
        "uts_buy": uts_buy,
        "uts_sell": uts_sell,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


urika_trend_strength.__doc__ = """
Name:
    Urika Trend Strength

Description:
    Closed-bar calculations for Urika Trend Strength.
    First finite candle on the reference path (one-based): uts_strength=20, uts_short=20, uts_long=20, uts_buy=1, uts_sell=1.

Sources:
    DrZY, Pine Script v5, archive 129482, revision 229138 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/rXz8C3C5_Urika%20Trend%20Strength.pine

Formula:
    Measure absolute distance to the mean and both rails in units of scaled population deviation. Detect distance crossings.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns uts_strength, uts_short, uts_long, uts_buy, uts_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['uts_strength', 'uts_short', 'uts_long', 'uts_buy', 'uts_sell']] = bta.urika_trend_strength(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.urika_trend_strength(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(urika_trend_strength)


if __name__ == "__main__":
    test()
