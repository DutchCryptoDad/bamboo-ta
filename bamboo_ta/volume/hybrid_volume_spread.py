"""Closed-bar calculation for archive study 29170."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hybrid_volume_spread(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 10,
    smoothing: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate hybrid volume spread."""
    positive(length=length, smoothing=smoothing)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # EMA body multiplied by the volume ratio, its EMA and zero crossings.
    hvs = (ema(close, length) - ema(open_, length)) * ratio(volume, volume.shift())
    hvs_signal = ema(hvs, smoothing)
    hvs_up = cross_up(hvs)
    hvs_down = cross_down(hvs)
    hvs_trend_up = cross_up(hvs_signal)
    hvs_trend_down = cross_down(hvs_signal)
    result = pd.DataFrame(
        {
            "hvs": hvs,
            "hvs_signal": hvs_signal,
            "hvs_up": hvs_up.astype(int),
            "hvs_down": hvs_down.astype(int),
            "hvs_trend_up": hvs_trend_up.astype(int),
            "hvs_trend_down": hvs_trend_down.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hybrid_volume_spread.__doc__ = """
Name:
    Hybrid Volume Spread

Description:
    Closed-bar outputs for Hybrid Volume Spread Analysis.
    First finite candle on the reference path (one-based):
    hvs=10, hvs_signal=29.
    Event or state columns: hvs_up, hvs_down, hvs_trend_up, hvs_trend_down.

Sources:
    traderharikrishna, Pine Script v6, archive 29170, revision 54534.
    https://github.com/eddiebelaval/openclaw-tradingview/blob/22db21575d57acd50c5faebc9e949d9767527928/pinescript/oscillators/hybrid-volume-spread-analysis.pine

Formula:
    EMA body multiplied by the volume ratio, its EMA and zero crossings.

Availability:
    Leading missing rows on the default reference input: 9
    (hvs); 28 (hvs_signal); 0 (hvs_up, hvs_down, hvs_trend_up, hvs_trend_down). A zero flag
    can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read hvs alongside hvs_signal on the same row. The individual fields are described below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 10.
    - smoothing (int): Smoothing in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hvs, hvs_signal, hvs_up, hvs_down, hvs_trend_up, hvs_trend_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hvs:
        Calculation in local variables: (ema(close, length) - ema(open_, length)) * ratio(volume,
        volume.shift())
    hvs_signal:
        Calculation in local variables: ema(hvs, smoothing)
    hvs_up:
        One when cross_up(hvs), otherwise zero.
    hvs_down:
        One when cross_down(hvs), otherwise zero.
    hvs_trend_up:
        One when cross_up(hvs_signal), otherwise zero.
    hvs_trend_down:
        One when cross_down(hvs_signal), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['hvs', 'hvs_signal', 'hvs_up', 'hvs_down', 'hvs_trend_up', 'hvs_trend_down']
    df[columns] = bta.hybrid_volume_spread(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hybrid_volume_spread(length=12, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.hybrid_volume_spread(df['open'], df['close'], df['volume'])
    feature = result['hvs']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hybrid_volume_spread", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hybrid_volume_spread)


if __name__ == "__main__":
    test()
