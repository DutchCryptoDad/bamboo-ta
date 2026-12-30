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
    """Calculate Logistic Equation."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # Apply the logistic transform in both directions to lagged price change using trailing
    # range as capacity.
    _change = close.diff(length)
    _span = highest(high, length) - lowest(low, length)
    _scaled = ratio(_change, _span)
    logistic_positive = _change * (1 + _scaled)
    logistic_negative = _change * (1 - _scaled)
    logistic_upper = _span / 2
    logistic_lower = -_span / 2
    result = pd.DataFrame(
        {
            "logistic_positive": logistic_positive,
            "logistic_negative": logistic_negative,
            "logistic_upper": logistic_upper,
            "logistic_lower": logistic_lower,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


logistic_equation.__doc__ = """
Name:
    Logistic Equation

Description:
    Apply the logistic transform in both directions to lagged price change using trailing
    range as capacity.
    First non-missing values on the default reference path (one-based): logistic_positive=15, logistic_negative=15, logistic_upper=1, logistic_lower=1.

Sources:
    RicardoSantos, Pine Script v4, archive 95954, revision 187521 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/HSpQnBax_Function%20-%20Logistic%20Equation.pine

Formula:
    Apply the logistic transform in both directions to lagged price change using trailing range as capacity.

Availability:
    Leading missing rows on the default reference input: 14
    (logistic_positive, logistic_negative); 0 (logistic_upper, logistic_lower). A zero flag
    can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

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

Column meaning + practical usage:
    logistic_positive:
        Calculation in local variables: _change * (1 + _scaled)
    logistic_negative:
        Calculation in local variables: _change * (1 - _scaled)
    logistic_upper:
        Calculation in local variables: _span / 2
    logistic_lower:
        Calculation in local variables: -_span / 2

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['logistic_positive', 'logistic_negative', 'logistic_upper', 'logistic_lower']] = bta.logistic_equation(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.logistic_equation(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.logistic_equation(df['high'], df['low'], df['close'])
    feature = result['logistic_positive']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("logistic_equation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(logistic_equation)


if __name__ == "__main__":
    test()
