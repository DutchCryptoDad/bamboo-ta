"""Closed-bar calculation for archive study 14237."""
import pandas as pd

from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_arbitrage(
    close: pd.Series,
    lag: int = 5,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volatility arbitrage."""
    positive(lag=lag, length=length)
    bounded(multiplier, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    va_roc = roc(close, lag)
    va_upper = multiplier * deviation(va_roc, length)
    va_lower = -va_upper
    result = pd.DataFrame({
        "va_roc": va_roc,
        "va_upper": va_upper,
        "va_lower": va_lower,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_arbitrage.__doc__ = """
Name:
    Volatility Arbitrage

Description:
    Closed-bar outputs for Volatility Arbitrage.
    First finite candle on the reference path (one-based):
    va_roc=6, va_upper=25, va_lower=25.

Sources:
    capissimo, Pine Script v4, archive 14237, revision 16555.
    https://github.com/capissimo/Pinescript-Laboratory/blob/3130853661f4a06b329937bbd6d777e2f30643e3/scripts/107-Volatility-Arbitrage.pine

Formula:
    Percentage momentum compared with symmetric population deviation limits.

Parameters:
    - close (pd.Series): Candle close values.
    - lag (int): Lag in bars. Default is 5.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns va_roc, va_upper, va_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['va_roc', 'va_upper', 'va_lower']
    df[columns] = bta.volatility_arbitrage(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_arbitrage(lag=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_arbitrage)


if __name__ == "__main__":
    test()
