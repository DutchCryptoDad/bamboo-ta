"""Closed-bar calculation for archive study 4590."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bounded_slope(
    close: pd.Series,
    lookback: int = 14,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate bounded slope."""
    positive(lookback=lookback, length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # RSI of the average price change per bar over the lookback.
    slope_rsi = rsi(close.diff(lookback) / lookback, length)
    result = pd.DataFrame(
        {
            "slope_rsi": slope_rsi,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


bounded_slope.__doc__ = """
Name:
    Bounded Slope

Description:
    Closed-bar outputs for The Bounded Slope Indicator.
    First finite candle on the reference path (one-based):
    slope_rsi=29.

Sources:
    Sofien-Kaabar, Pine Script v5, archive 4590, revision 4604.
    https://www.tradingview.com/script/gTYXu41z-The-Bounded-Slope-Indicator/

Formula:
    RSI of the average price change per bar over the lookback.

Availability:
    Leading missing rows on the default reference input: 28
    (slope_rsi). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use slope_rsi as the Bounded Slope output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - close (pd.Series): Candle close values.
    - lookback (int): Lookback in bars. Default is 14.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns slope_rsi.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    slope_rsi:
        Calculation in local variables: rsi(close.diff(lookback) / lookback, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['slope_rsi']
    df[columns] = bta.bounded_slope(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.bounded_slope(lookback=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.bounded_slope(df['close'])
    feature = result['slope_rsi']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bounded_slope", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bounded_slope)


if __name__ == "__main__":
    test()
