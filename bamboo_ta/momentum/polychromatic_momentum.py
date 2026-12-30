"""Closed-bar calculation for archive study 1664."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def polychromatic_momentum(
    close: pd.Series,
    length: int = 14,
    smoothing: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate polychromatic momentum."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Average momentum adjusted by its change over the same lag.
    delta = close.diff(length)
    pmi = mean(delta - delta.diff(length) / length, smoothing)
    result = pd.DataFrame(
        {
            "pmi": pmi,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


polychromatic_momentum.__doc__ = """
Name:
    Polychromatic Momentum

Description:
    Closed-bar outputs for Basic Polychromatic Momentum Indicator.
    First finite candle on the reference path (one-based):
    pmi=30.

Sources:
    sentello88, Pine Script v4, archive 1664, revision 1665.
    https://www.tradingview.com/script/otxlcLj0-Basic-Polychromatic-Momentum-Indicator/

Formula:
    Average momentum adjusted by its change over the same lag.

Availability:
    Leading missing rows on the default reference input: 29
    (pmi). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use pmi as the Polychromatic Momentum output. Compare consecutive valid observations on
    the original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - smoothing (int): Smoothing in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pmi.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pmi:
        Calculation in local variables: mean(delta - delta.diff(length) / length, smoothing)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pmi']
    df[columns] = bta.polychromatic_momentum(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.polychromatic_momentum(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.polychromatic_momentum(df['close'])
    feature = result['pmi']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("polychromatic_momentum", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(polychromatic_momentum)


if __name__ == "__main__":
    test()
