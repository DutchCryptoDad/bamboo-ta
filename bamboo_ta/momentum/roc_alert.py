"""Closed-bar Roc Alert calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import roc, cross_up, cross_down
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def roc_alert(
    close: pd.Series,
    length: int = 4,
    threshold: float = 1.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    bounded(threshold, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    roca_value = roc(close, length)
    roca_up = cross_up(roca_value - threshold).astype(int)
    roca_down = cross_down(roca_value + threshold).astype(int)
    roca_any = roca_up | roca_down
    result = pd.DataFrame({
        "roca_value": roca_value,
        "roca_up": roca_up,
        "roca_down": roca_down,
        "roca_any": roca_any,
    }, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


roc_alert.__doc__ = """
Name:
    Roc Alert

Description:
    Closed-bar calculations for ROC Alert [Gu5].
    First finite candle on the reference path (one-based): roca_value=5, roca_up=1, roca_down=1, roca_any=1.

Sources:
    gu5tavo71, Pine Script v4, archive 99178, revision 191472 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/KvX3zVVE_ROC%20Alert%20%5BGu5%5D.pine

Formula:
    Detect ROC crossing above the positive threshold or below its negative counterpart.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 4.
    - threshold (float): Comparison level. Default is 1.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns roca_value, roca_up, roca_down, roca_any.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['roca_value', 'roca_up', 'roca_down', 'roca_any']] = bta.roc_alert(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.roc_alert(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(roc_alert)


if __name__ == "__main__":
    test()
