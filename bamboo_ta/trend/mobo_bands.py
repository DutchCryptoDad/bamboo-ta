"""Closed-bar calculation for archive study 125959."""
import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_series import mean, state
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def mobo_bands(
    close: pd.Series,
    length: int = 10,
    displace: int = 0,
    lower: float = -0.8,
    upper: float = 0.8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate mobo bands."""
    positive(length=length)
    if type(displace) is not int or displace < 0:
        raise ValueError("displace must be a nonnegative integer")
    bounded(lower, -np.inf)
    bounded(upper, -np.inf)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    mobo_mid = mean(close, length).shift(displace)
    dev = deviation(close, length).shift(displace)
    mobo_upper = mobo_mid + upper * dev
    mobo_lower = mobo_mid + lower * dev
    mobo_state = state(close > mobo_upper, close < mobo_lower)
    changed = mobo_state.diff() != 0
    mobo_up = changed & (mobo_state == 2)
    mobo_down = changed & (mobo_state == -2)
    result = pd.DataFrame({
        "mobo_mid": mobo_mid,
        "mobo_upper": mobo_upper,
        "mobo_lower": mobo_lower,
        "mobo_state": mobo_state.astype(int),
        "mobo_up": mobo_up.astype(int),
        "mobo_down": mobo_down.astype(int),
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


mobo_bands.__doc__ = """
Name:
    Mobo Bands

Description:
    Closed-bar outputs for MoBo Bands - Momentum Breakout Indicator.
    First finite candle on the reference path (one-based):
    mobo_mid=10, mobo_upper=10, mobo_lower=10.
    Event or state columns: mobo_state, mobo_up, mobo_down.

Sources:
    NPR21, Pine Script v5, archive 125959, revision 224752.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ni2O7qLU_MoBo%20Bands%20-%20Momentum%20Breakout%20Indicator.pine

Formula:
    Lagged deviation bands retaining the most recent breakout direction inside the channel.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - displace (int): Nonnegative band delay. Default is 0.
    - lower (float): Lower coefficient. Default is -0.8.
    - upper (float): Upper coefficient. Default is 0.8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mobo_mid, mobo_upper, mobo_lower, mobo_state, mobo_up, mobo_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mobo_mid', 'mobo_upper', 'mobo_lower', 'mobo_state', 'mobo_up', 'mobo_down']
    df[columns] = bta.mobo_bands(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.mobo_bands(length=12, displace=1, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(mobo_bands)


if __name__ == "__main__":
    test()
