"""Independent calculation for archive study 1254."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_pivot_support_resistance(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    lookback: int = 24,
    envelope: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate rolling pivot support resistance at candle close."""
    positive(lookback=lookback, envelope=envelope)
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

    # Average trailing high, low and mean close. Double the pivot extremes over the envelope and
    # subtract the opposite price extreme.
    top = high.rolling(lookback, min_periods=1).max()
    bottom = low.rolling(lookback, min_periods=1).min()
    pivot = (top + bottom + close.rolling(lookback).mean()) / 3
    pivot_support = 2 * pivot.rolling(envelope, min_periods=1).min() - top
    pivot_resistance = 2 * pivot.rolling(envelope, min_periods=1).max() - bottom
    support_cross = (close > pivot_support) & (close.shift() < pivot_support.shift())
    resistance_cross = (close < pivot_resistance) & (close.shift() > pivot_resistance.shift())
    result = pd.DataFrame(
        {
            "pivot_support": pivot_support,
            "pivot_resistance": pivot_resistance,
            "support_cross": support_cross.astype(int),
            "resistance_cross": resistance_cross.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_pivot_support_resistance.__doc__ = """
Name:
    K's Pivot Points

Description:
    Crosses require strict inequalities on both closes. The source envelope is 12.
    Earliest meaningful default value or event on a dense series: candle 24.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 1254, revision 1255.
    https://www.tradingview.com/script/d9w7Cwct-K-s-Pivot-Points/

Formula:
    Average trailing high, low and mean close. Double the pivot extremes over the
    envelope and subtract the opposite price extreme.

Availability:
    Leading missing rows on the default reference input: 23
    (pivot_support, pivot_resistance); 0 (support_cross, resistance_cross). A zero flag can
    precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read pivot_support alongside pivot_resistance on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lookback (int): Reference window. Default is 24.
    - envelope (int): Pivot envelope window. Default is 12.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pivot_support, pivot_resistance, support_cross, resistance_cross.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pivot_support:
        Calculation in local variables: 2 * pivot.rolling(envelope, min_periods=1).min() - top
    pivot_resistance:
        Calculation in local variables: 2 * pivot.rolling(envelope, min_periods=1).max() - bottom
    support_cross:
        One when (close > pivot_support) & (close.shift() < pivot_support.shift()), otherwise
        zero.
    resistance_cross:
        One when (close < pivot_resistance) & (close.shift() > pivot_resistance.shift()),
        otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pivot_support', 'pivot_resistance', 'support_cross', 'resistance_cross']
    df[columns] = bta.rolling_pivot_support_resistance(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.rolling_pivot_support_resistance(lookback=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.rolling_pivot_support_resistance(df['high'], df['low'], df['close'])
    feature = result['pivot_support']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_pivot_support_resistance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_pivot_support_resistance)


if __name__ == "__main__":
    test()
