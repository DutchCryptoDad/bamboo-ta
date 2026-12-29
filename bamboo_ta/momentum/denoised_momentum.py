"""Closed-bar calculation for archive study 99769."""
import pandas as pd

from bamboo_ta._pine_stats import ema, positive_log, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def denoised_momentum(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 21,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate denoised momentum."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (high, low, close,)):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    dn_source = (ema((high + low + close) / 3, 5) + (high + low) / 2 + (close + close.shift()) / 2) / 3
    dn_momentum = 100 * positive_log(ratio(dn_source, dn_source.shift(length)))
    dn_return = 100 * positive_log(ratio(dn_source, dn_source.shift()))
    dn_average = mean(close, length)
    dn_filtered = mean(dn_source, length)
    result = pd.DataFrame({
        "dn_momentum": dn_momentum,
        "dn_return": dn_return,
        "dn_average": dn_average,
        "dn_filtered": dn_filtered,
        "dn_source": dn_source,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


denoised_momentum.__doc__ = """
Name:
    Denoised Momentum

Description:
    Closed-bar outputs for DeNoised Momentum [OmegaTools].
    First finite candle on the reference path (one-based):
    dn_momentum=26, dn_return=6, dn_average=21, dn_filtered=25, dn_source=5.

Sources:
    OmegaTools, Pine Script v5, archive 99769, revision 192216.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/LYADcBo8_DeNoised%20Momentum%20%5BOmegaTools%5D.pine

Formula:
    Log changes and moving averages of a blend of EMA typical price, midpoint and two closes.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 21.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dn_momentum, dn_return, dn_average, dn_filtered, dn_source.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dn_momentum', 'dn_return', 'dn_average', 'dn_filtered', 'dn_source']
    df[columns] = bta.denoised_momentum(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.denoised_momentum(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(denoised_momentum)


if __name__ == "__main__":
    test()
