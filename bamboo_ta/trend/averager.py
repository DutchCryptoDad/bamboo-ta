"""Closed-bar Averager calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean, highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def averager(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 45,
    fast: int = 3,
    slow: int = 8,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Averager."""
    positive(period=period, fast=fast, slow=slow)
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

    # Divide the trailing high-low span into six intervals. Fast and slow averages determine
    # direction.
    avg_low = lowest(low, period)
    avg_high = highest(high, period)
    _step = (avg_high - avg_low) / 6
    avg_level1 = avg_low + _step
    avg_level2 = avg_low + 2 * _step
    avg_level3 = avg_low + 3 * _step
    avg_level4 = avg_low + 4 * _step
    avg_level5 = avg_low + 5 * _step
    _spread = mean(close, fast) - mean(close, slow)
    avg_up = (_spread > 0).astype(int)
    avg_down = (_spread < 0).astype(int)
    result = pd.DataFrame(
        {
            "avg_low": avg_low,
            "avg_high": avg_high,
            "avg_level1": avg_level1,
            "avg_level2": avg_level2,
            "avg_level3": avg_level3,
            "avg_level4": avg_level4,
            "avg_level5": avg_level5,
            "avg_up": avg_up,
            "avg_down": avg_down,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


averager.__doc__ = """
Name:
    Averager

Description:
    Divide the trailing high-low span into six intervals. Fast and slow averages determine
    direction.
    First non-missing values on the default reference path (one-based): avg_low=1, avg_high=1, avg_level1=1, avg_level2=1, avg_level3=1, avg_level4=1, avg_level5=1, avg_up=1, avg_down=1.

Sources:
    gnutovv, Pine Script v5, archive 3470, revision 3482 (MPL-2.0).
    https://www.tradingview.com/script/pdUGLvq0-averager/

Formula:
    Divide the trailing high-low span into six intervals. Fast and slow averages determine direction.

Availability:
    Leading missing rows on the default reference input: 0
    (avg_low, avg_high, avg_level1, avg_level2, avg_level3, avg_level4, avg_level5, avg_up,
    avg_down). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read avg_low alongside avg_high on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Period in bars. Default is 45.
    - fast (int): Fast in bars. Default is 3.
    - slow (int): Slow in bars. Default is 8.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns avg_low, avg_high, avg_level1, avg_level2, avg_level3, avg_level4, avg_level5, avg_up, avg_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    avg_low:
        Calculation in local variables: lowest(low, period)
    avg_high:
        Calculation in local variables: highest(high, period)
    avg_level1:
        Calculation in local variables: avg_low + _step
    avg_level2:
        Calculation in local variables: avg_low + 2 * _step
    avg_level3:
        Calculation in local variables: avg_low + 3 * _step
    avg_level4:
        Calculation in local variables: avg_low + 4 * _step
    avg_level5:
        Calculation in local variables: avg_low + 5 * _step
    avg_up:
        Calculation in local variables: (_spread > 0).astype(int)
    avg_down:
        Calculation in local variables: (_spread < 0).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['avg_low', 'avg_high', 'avg_level1', 'avg_level2', 'avg_level3', 'avg_level4', 'avg_level5', 'avg_up', 'avg_down']] = bta.averager(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.averager(period=48, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.averager(df['high'], df['low'], df['close'])
    feature = result['avg_low']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("averager", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(averager)


if __name__ == "__main__":
    test()
