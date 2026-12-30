"""Closed-bar calculation for archive study 109112."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, ema
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def market_pressure_differential(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 100,
    atr_length: int = 21,
    scale: float = 1.0,
    window: int = 200,
    body_weight: float = 0.5,
    wick_weight: float = 0.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate market pressure differential."""
    positive(length=length, atr_length=atr_length, window=window)
    bounded(scale, 0)
    bounded(body_weight, -np.inf)
    bounded(wick_weight, -np.inf)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    # EMA of weighted body and wick imbalance scaled by deviation and projected in ATR units.
    span = (high - low).clip(lower=1e-06)
    raw = (body_weight * (close - open_) + wick_weight * (open_ + close - high - low)) / span
    pressure = ema(raw, length)
    mpd = pressure / deviation(pressure, window).clip(lower=1e-06)
    width = mpd * chart_atr(high, low, close, atr_length) * scale
    mpd_upper = close + width
    mpd_lower = close - width
    result = pd.DataFrame(
        {
            "mpd": mpd,
            "mpd_upper": mpd_upper,
            "mpd_lower": mpd_lower,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


market_pressure_differential.__doc__ = """
Name:
    Market Pressure Differential

Description:
    Closed-bar outputs for Market Pressure Differential (MPD) [SharpStrat].
    First finite candle on the reference path (one-based):
    mpd=299, mpd_upper=299, mpd_lower=299.

Sources:
    SharpStrat, Pine Script v6, archive 109112, revision 203736.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/VPQKjQGh_Market%20Pressure%20Differential%20%28MPD%29%20%5BSharpStrat%5D.pine

Formula:
    EMA of weighted body and wick imbalance scaled by deviation and projected in ATR units.

Availability:
    Leading missing rows on the default reference input: 298
    (mpd, mpd_upper, mpd_lower). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 100.
    - atr_length (int): Atr length in bars. Default is 21.
    - scale (float): ATR multiplier. Default is 1.0.
    - window (int): Window in bars. Default is 200.
    - body_weight (float): Body weight coefficient. Default is 0.5.
    - wick_weight (float): Wick weight coefficient. Default is 0.5.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mpd, mpd_upper, mpd_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mpd:
        Calculation in local variables: pressure / deviation(pressure, window).clip(lower=1e-06)
    mpd_upper:
        Calculation in local variables: close + width
    mpd_lower:
        Calculation in local variables: close - width

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['mpd', 'mpd_upper', 'mpd_lower']
    df[columns] = bta.market_pressure_differential(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.market_pressure_differential(length=102, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.market_pressure_differential(df['open'], df['high'], df['low'], df['close'])
    feature = result['mpd']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("market_pressure_differential", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(market_pressure_differential)


if __name__ == "__main__":
    test()
