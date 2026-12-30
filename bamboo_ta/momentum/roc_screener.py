"""Closed-bar Roc Screener calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import roc
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def roc_screener(
    close: pd.Series,
    length: int = 195,
    threshold: float = 1.0,
    extra_points: float = 5.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    bounded(threshold, 0)
    bounded(extra_points, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    rocs_value = roc(close, length)
    rocs_signal = (rocs_value >= threshold + extra_points).astype(int)
    result = pd.DataFrame({
        "rocs_value": rocs_value,
        "rocs_signal": rocs_signal,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


roc_screener.__doc__ = """
Name:
    Roc Screener

Description:
    Closed-bar calculations for Custom ROC Screener.
    First finite candle on the reference path (one-based): rocs_value=196, rocs_signal=1.

Sources:
    Tensera, Pine Script v6, archive 92308, revision 182976 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/DX4g0ylv_Custom%20ROC%20Screener.pine

Formula:
    Test whether percentage ROC reaches the sum of the two thresholds.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 195.
    - threshold (float): Comparison level. Default is 1.0.
    - extra_points (float): Additional percentage points. Default is 5.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rocs_value, rocs_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rocs_value', 'rocs_signal']] = bta.roc_screener(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.roc_screener(length=198, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(roc_screener)


if __name__ == "__main__":
    test()
