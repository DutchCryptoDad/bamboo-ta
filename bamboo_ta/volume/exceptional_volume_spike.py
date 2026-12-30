"""Closed-bar calculation for archive study 990."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_series import cross_down, cross_up, highest, lowest, mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def exceptional_volume_spike(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    lookback: int = 200,
    length: int = 20,
    threshold: float = 4.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate exceptional volume spike."""
    positive(lookback=lookback, length=length)
    bounded(threshold, 0)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Compare EMAs of extraordinary and ordinary volume with rolling extremes and a price EMA.
    evs_spike = ratio(volume, mean(volume, lookback)) > threshold
    spread = ema(volume.where(evs_spike, 0), length) - ema(volume.where(~evs_spike, 0), length)
    evs_up = cross_up(spread)
    evs_down = cross_down(spread)
    evs_high = highest(high, lookback)
    evs_low = lowest(low, lookback)
    evs_ema = ema(close, length)
    result = pd.DataFrame(
        {
            "evs_high": evs_high,
            "evs_low": evs_low,
            "evs_ema": evs_ema,
            "evs_spike": evs_spike.astype(int),
            "evs_up": evs_up.astype(int),
            "evs_down": evs_down.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


exceptional_volume_spike.__doc__ = """
Name:
    Exceptional Volume Spike

Description:
    Closed-bar outputs for Exceptional Volume Spike - Potential Trend Reversal Indicator.
    First finite candle on the reference path (one-based):
    evs_high=1, evs_low=1, evs_ema=20.
    Event or state columns: evs_spike, evs_up, evs_down.

Sources:
    Tradager, Pine Script v5, archive 990, revision 991.
    https://www.tradingview.com/script/pT083ycf-Exceptional-Volume-Spike-Potential-Trend-Reversal-Indicator/

Formula:
    Compare EMAs of extraordinary and ordinary volume with rolling extremes and a price EMA.

Availability:
    Leading missing rows on the default reference input: 0
    (evs_high, evs_low, evs_spike, evs_up, evs_down); 19 (evs_ema). A zero flag can precede
    valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read evs_high alongside evs_low on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - lookback (int): Lookback in bars. Default is 200.
    - length (int): Length in bars. Default is 20.
    - threshold (float): Trigger level. Default is 4.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns evs_high, evs_low, evs_ema, evs_spike, evs_up, evs_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    evs_high:
        Calculation in local variables: highest(high, lookback)
    evs_low:
        Calculation in local variables: lowest(low, lookback)
    evs_ema:
        Calculation in local variables: ema(close, length)
    evs_spike:
        One when ratio(volume, mean(volume, lookback)) > threshold, otherwise zero.
    evs_up:
        One when cross_up(spread), otherwise zero.
    evs_down:
        One when cross_down(spread), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['evs_high', 'evs_low', 'evs_ema', 'evs_spike', 'evs_up', 'evs_down']
    df[columns] = bta.exceptional_volume_spike(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.exceptional_volume_spike(lookback=202, threshold=2.0, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.exceptional_volume_spike(df['high'], df['low'], df['close'], df['volume'])
    feature = result['evs_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("exceptional_volume_spike", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(exceptional_volume_spike)


if __name__ == "__main__":
    test()
