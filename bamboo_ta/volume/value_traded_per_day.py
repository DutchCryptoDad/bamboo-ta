"""Closed-bar Value Traded Per Day calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def value_traded_per_day(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (open_, high, low, close, volume,)):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    vtpd_value = (open_ + high + low + close) / 4 * volume
    vtpd_mean = mean(vtpd_value, length)
    result = pd.DataFrame({
        "vtpd_value": vtpd_value,
        "vtpd_mean": vtpd_mean,
    }, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


value_traded_per_day.__doc__ = """
Name:
    Value Traded Per Day

Description:
    Closed-bar calculations for Value traded per day.
    First finite candle on the reference path (one-based): vtpd_value=1, vtpd_mean=10.

Sources:
    doppelgunner, Pine Script v5, archive 4838, revision 4852 (MPL-2.0).
    https://www.tradingview.com/script/XEAcNBSS-Value-traded-per-day/

Formula:
    Multiply OHLC4 by volume and smooth over bars. Daily turnover requires daily candles.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vtpd_value, vtpd_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vtpd_value', 'vtpd_mean']] = bta.value_traded_per_day(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.value_traded_per_day(length=13, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(value_traded_per_day)


if __name__ == "__main__":
    test()
