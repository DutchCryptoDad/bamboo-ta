"""Closed-bar calculation for archive study 1468."""

import pandas as pd

from bamboo_ta._pine_series import mean, roc
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_speedometer(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volatility speedometer."""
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

    # Percentage rate of change of ATR 14 and its trailing average.
    vol_speed = roc(chart_atr(high, low, close, 14), length)
    vol_speed_mean = mean(vol_speed, length)
    result = pd.DataFrame(
        {
            "vol_speed": vol_speed,
            "vol_speed_mean": vol_speed_mean,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_speedometer.__doc__ = """
Name:
    Volatility Speedometer

Description:
    Closed-bar outputs for Volatility Speedometer.
    First finite candle on the reference path (one-based):
    vol_speed=28, vol_speed_mean=41.

Sources:
    LeafAlgo, Pine Script v5, archive 1468, revision 1469.
    https://www.tradingview.com/script/WIM5KvCp-Volatility-Speedometer/

Formula:
    Percentage rate of change of ATR 14 and its trailing average.

Availability:
    Leading missing rows on the default reference input: 27
    (vol_speed); 40 (vol_speed_mean). A zero flag can precede valid inputs. Evaluate signals
    on closed candles.

Interpretation:
    Read vol_speed alongside vol_speed_mean on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vol_speed, vol_speed_mean.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vol_speed:
        Calculation in local variables: roc(chart_atr(high, low, close, 14), length)
    vol_speed_mean:
        Calculation in local variables: mean(vol_speed, length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vol_speed', 'vol_speed_mean']
    df[columns] = bta.volatility_speedometer(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volatility_speedometer(length=16, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volatility_speedometer(df['high'], df['low'], df['close'])
    feature = result['vol_speed']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_speedometer", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_speedometer)


if __name__ == "__main__":
    test()
