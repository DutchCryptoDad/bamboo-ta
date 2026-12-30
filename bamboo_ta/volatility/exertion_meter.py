"""Closed-bar calculation for archive study 114768."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def exertion_meter(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 7,
    window: int = 7,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate exertion meter."""
    positive(length=length, window=window)
    bounded(multiplier, 0)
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

    # Sum of outward high and low extensions as percent of previous ATR with a deviation limit.
    move = high.diff().clip(lower=0) + (-low.diff()).clip(lower=0)
    exertion = 100 * ratio(move, chart_atr(high, low, close, length).shift())
    exertion_limit = mean(exertion, window) + multiplier * deviation(exertion, window)
    result = pd.DataFrame(
        {
            "exertion": exertion,
            "exertion_limit": exertion_limit,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


exertion_meter.__doc__ = """
Name:
    Exertion Meter

Description:
    Closed-bar outputs for Exertion Meter.
    First finite candle on the reference path (one-based):
    exertion=8, exertion_limit=14.

Sources:
    racer8, Pine Script v4, archive 114768, revision 210777.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/bX9aAXjt_Exertion%20Meter.pine

Formula:
    Sum of outward high and low extensions as percent of previous ATR with a deviation limit.

Availability:
    Leading missing rows on the default reference input: 7
    (exertion); 13 (exertion_limit). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read exertion alongside exertion_limit on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 7.
    - window (int): Window in bars. Default is 7.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns exertion, exertion_limit.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    exertion:
        Calculation in local variables: 100 * ratio(move, chart_atr(high, low, close,
        length).shift())
    exertion_limit:
        Calculation in local variables: mean(exertion, window) + multiplier * deviation(exertion,
        window)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['exertion', 'exertion_limit']
    df[columns] = bta.exertion_meter(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.exertion_meter(length=9, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.exertion_meter(df['high'], df['low'], df['close'])
    feature = result['exertion']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exertion_meter", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(exertion_meter)


if __name__ == "__main__":
    test()
