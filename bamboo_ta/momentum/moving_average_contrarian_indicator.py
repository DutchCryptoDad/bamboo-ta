"""Closed-bar Moving Average Contrarian Indicator calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import mean, location
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def moving_average_contrarian_indicator(
    close: pd.Series,
    length: int = 40,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    _distance = close - mean(close, length)
    maci = 100 * location(_distance, _distance, _distance, length)
    maci_mean = mean(maci, length)
    result = pd.DataFrame({
        "maci": maci,
        "maci_mean": maci_mean,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


moving_average_contrarian_indicator.__doc__ = """
Name:
    Moving Average Contrarian Indicator

Description:
    Closed-bar calculations for Moving Average Contrarian Indicator.
    First finite candle on the reference path (one-based): maci=41, maci_mean=80.

Sources:
    LeafAlgo, Pine Script v5, archive 1420, revision 1421 (MPL-2.0).
    https://www.tradingview.com/script/T9QXtBlL-Moving-Average-Contrarian-Indicator/

Formula:
    Rescale close minus its moving average to 0–100 over the trailing distance range, then average.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 40.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns maci, maci_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['maci', 'maci_mean']] = bta.moving_average_contrarian_indicator(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.moving_average_contrarian_indicator(length=43, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(moving_average_contrarian_indicator)


if __name__ == "__main__":
    test()
