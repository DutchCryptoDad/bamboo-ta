"""Closed-bar calculation for archive study 4202."""
import pandas as pd

from bamboo_ta._pine_stats import ema
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def high_low_difference(
    high: pd.Series,
    low: pd.Series,
    length: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate high low difference."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (high, low,)):
        return None
    high = high.astype(float)
    low = low.astype(float)

    hld_high = high.diff().abs()
    hld_low = -low.diff().abs()
    hld_difference = hld_high + hld_low
    hld_ema = ema(hld_difference, length)
    result = pd.DataFrame({
        "hld_high": hld_high,
        "hld_low": hld_low,
        "hld_difference": hld_difference,
        "hld_ema": hld_ema,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


high_low_difference.__doc__ = """
Name:
    High Low Difference

Description:
    Closed-bar outputs for Highs/Lows difference [OrganicPunch].
    First finite candle on the reference path (one-based):
    hld_high=2, hld_low=2, hld_difference=2, hld_ema=8.

Sources:
    OrganicPunch, Pine Script v5, archive 4202, revision 4216.
    https://www.tradingview.com/script/1ItghQo8-Highs-Lows-difference-OrganicPunch/

Formula:
    Difference between absolute changes in highs and lows and its EMA.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hld_high, hld_low, hld_difference, hld_ema.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hld_high', 'hld_low', 'hld_difference', 'hld_ema']
    df[columns] = bta.high_low_difference(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.high_low_difference(length=9, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(high_low_difference)


if __name__ == "__main__":
    test()
