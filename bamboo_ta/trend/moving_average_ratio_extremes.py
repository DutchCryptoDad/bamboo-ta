"""Closed-bar Moving Average Ratio Extremes calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import mean, highest, lowest, slope
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def moving_average_ratio_extremes(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 50,
    lookback: int = 63,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length, lookback=lookback)
    if length < 2:
        raise ValueError("Regression requires at least two observations")
    if any(verify_series(x, 1) is None for x in (open_, high, low, close,)):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    mare_ratio = ratio(close, mean((open_ + high + low + close) / 4, length))
    mare_high = highest(mare_ratio, lookback)
    mare_low = lowest(mare_ratio, lookback)
    mare_mid = (mare_high + mare_low) / 2
    mare_fit = mean(mare_ratio, length) + slope(mare_ratio, length) * ((length - 1) / 2)
    result = pd.DataFrame({
        "mare_ratio": mare_ratio,
        "mare_high": mare_high,
        "mare_low": mare_low,
        "mare_mid": mare_mid,
        "mare_fit": mare_fit,
    }, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


moving_average_ratio_extremes.__doc__ = """
Name:
    Moving Average Ratio Extremes

Description:
    Closed-bar calculations for Top - Bottom Using MA.
    First finite candle on the reference path (one-based): mare_ratio=50, mare_high=50, mare_low=50, mare_mid=50, mare_fit=99.

Sources:
    jadeja_rajdeep, Pine Script v5, archive 1145, revision 1146 (MPL-2.0).
    https://www.tradingview.com/script/KOM8PdVK-Top-Bottom-Using-MA/

Formula:
    Divide close by the OHLC4 mean. Track range, midpoint and fitted regression endpoint.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - lookback (int): Lookback in bars. Default is 63.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mare_ratio, mare_high, mare_low, mare_mid, mare_fit.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mare_ratio', 'mare_high', 'mare_low', 'mare_mid', 'mare_fit']] = bta.moving_average_ratio_extremes(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.moving_average_ratio_extremes(length=53, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(moving_average_ratio_extremes)


if __name__ == "__main__":
    test()
