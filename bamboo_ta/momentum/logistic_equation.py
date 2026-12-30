"""Closed-bar Logistic Equation calculation for Expansion 004."""
import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def logistic_equation(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (high, low, close,)):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    _change = close.diff(length)
    _span = highest(high, length) - lowest(low, length)
    _scaled = ratio(_change, _span)
    logistic_positive = _change * (1 + _scaled)
    logistic_negative = _change * (1 - _scaled)
    logistic_upper = _span / 2
    logistic_lower = -_span / 2
    result = pd.DataFrame({
        "logistic_positive": logistic_positive,
        "logistic_negative": logistic_negative,
        "logistic_upper": logistic_upper,
        "logistic_lower": logistic_lower,
    }, index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


logistic_equation.__doc__ = """
Name:
    Logistic Equation

Description:
    Closed-bar calculations for Function - Logistic Equation.
    First finite candle on the reference path (one-based): logistic_positive=15, logistic_negative=15, logistic_upper=1, logistic_lower=1.

Sources:
    RicardoSantos, Pine Script v4, archive 95954, revision 187521 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/HSpQnBax_Function%20-%20Logistic%20Equation.pine

Formula:
    Apply the logistic transform in both directions to lagged price change using trailing range as capacity.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns logistic_positive, logistic_negative, logistic_upper, logistic_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['logistic_positive', 'logistic_negative', 'logistic_upper', 'logistic_lower']] = bta.logistic_equation(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.logistic_equation(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(logistic_equation)


if __name__ == "__main__":
    test()
