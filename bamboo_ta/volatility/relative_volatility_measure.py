"""Closed-bar calculation for archive study 5810."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def relative_volatility_measure(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate relative volatility measure."""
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

    # Range position of mean Wilder ATR across 3, 5, 8, 55, 89 and 144 bars.
    combined = sum((chart_atr(high, low, close, n) for n in (3, 5, 8, 55, 89, 144))) / 6
    floor = lowest(combined, length)
    rvm = 100 * (combined - floor) / (highest(combined, length) - floor).clip(lower=0.001)
    result = pd.DataFrame(
        {
            "rvm": rvm,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


relative_volatility_measure.__doc__ = """
Name:
    Relative Volatility Measure

Description:
    Closed-bar outputs for Relative Volatility Measure (RVM).
    First finite candle on the reference path (one-based):
    rvm=144.

Sources:
    AIFinPlot, Pine Script v5, archive 5810, revision 5830.
    https://www.tradingview.com/script/Ae9cNmI4-Relative-Volatility-Measure-RVM/

Formula:
    Range position of mean Wilder ATR across 3, 5, 8, 55, 89 and 144 bars.

Availability:
    Leading missing rows on the default reference input: 143
    (rvm). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use rvm as the Relative Volatility Measure output. Compare consecutive valid observations
    on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 15.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rvm.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rvm:
        Calculation in local variables: 100 * (combined - floor) / (highest(combined, length) -
        floor).clip(lower=0.001)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['rvm']
    df[columns] = bta.relative_volatility_measure(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.relative_volatility_measure(length=17, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.relative_volatility_measure(df['high'], df['low'], df['close'])
    feature = result['rvm']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("relative_volatility_measure", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(relative_volatility_measure)


if __name__ == "__main__":
    test()
