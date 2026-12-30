"""Closed-bar K Volatility Bands calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def k_volatility_bands(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 13,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (high, low, close,)):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    kvb_mid = (highest(high, length) + lowest(low, length)) / 2
    _width = multiplier * highest(deviation(close, length), length)
    kvb_upper = kvb_mid + _width
    kvb_lower = kvb_mid - _width
    result = pd.DataFrame({
        "kvb_mid": kvb_mid,
        "kvb_upper": kvb_upper,
        "kvb_lower": kvb_lower,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


k_volatility_bands.__doc__ = """
Name:
    K Volatility Bands

Description:
    Closed-bar calculations for K's Volatility Bands.
    First finite candle on the reference path (one-based): kvb_mid=1, kvb_upper=13, kvb_lower=13.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 5123, revision 5139 (MPL-2.0).
    https://www.tradingview.com/script/Pb3QDV5G-K-s-Volatility-Bands/

Formula:
    Center on the trailing range midpoint. Width uses the peak rolling population deviation.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 13.
    - multiplier (float): Scale factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns kvb_mid, kvb_upper, kvb_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['kvb_mid', 'kvb_upper', 'kvb_lower']] = bta.k_volatility_bands(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.k_volatility_bands(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(k_volatility_bands)


if __name__ == "__main__":
    test()
