"""Closed-bar Hammer Range Signals calculation."""

import pandas as pd
import numpy as np
from bamboo_ta._pine_series import mean, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive, bounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hammer_range_signals(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 5,
    volume_length: int = 20,
    volume_factor: float = 1.1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Hammer Range Signals."""
    positive(length=length, volume_length=volume_length)
    bounded(volume_factor, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Require a dominant lower wick over 40 percent at a trailing low. Separate nondecreasing
    # range from contraction. Compare volume to the prior average.
    lower_wick = np.minimum(open_, close) - low
    upper_wick = high - np.maximum(open_, close)
    bar_range = high - low
    hammer = (
        (ratio(lower_wick, bar_range) > 0.4)
        & (lower_wick > upper_wick)
        & (low == lowest(low, length))
    )
    values = (
        hammer & (bar_range >= bar_range.shift()),
        hammer & ~(bar_range >= bar_range.shift()),
        volume > mean(volume.shift(), volume_length) * volume_factor,
    )
    result = pd.DataFrame(
        dict(zip(["hrs_expanding", "hrs_contracting", "hrs_high_volume"], values, strict=True)),
        index=open_.index,
    )
    for column in ["hrs_expanding", "hrs_contracting", "hrs_high_volume"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hammer_range_signals.__doc__ = """
Name:
    Hammer Range Signals

Description:
    Require a dominant lower wick over 40 percent at a trailing low. Separate nondecreasing
    range from contraction. Compare volume to the prior average.
    First non-missing values on the default reference path (one-based): hrs_expanding=1, hrs_contracting=1, hrs_high_volume=1.

Sources:
    Kliphten, Pine Script v4, archive 92486, revision 183195 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/DjpZ08Oz_Hammers.pine

Formula:
    Require a dominant lower wick over 40 percent at a trailing low. Separate nondecreasing range from contraction. Compare volume to the prior average.

Availability:
    Leading missing rows on the default reference input: 0
    (hrs_expanding, hrs_contracting, hrs_high_volume). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Expanding includes a range equal to the prior range. Contracting requires the other
    qualifying wick case. The high-volume flag is independent and uses only prior bars for its
    benchmark.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 5.
    - volume_length (int): Volume length in bars. Default is 20.
    - volume_factor (float): Volume factor. Default is 1.1.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns hrs_expanding, hrs_contracting, hrs_high_volume.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    hrs_expanding:
        Calculation in local variables: hammer & (bar_range >= bar_range.shift())
    hrs_contracting:
        Calculation in local variables: hammer & ~(bar_range >= bar_range.shift())
    hrs_high_volume:
        Calculation in local variables: volume > mean(volume.shift(), volume_length) *
        volume_factor

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['hrs_expanding', 'hrs_contracting', 'hrs_high_volume']] = bta.hammer_range_signals(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.hammer_range_signals(length=7, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.hammer_range_signals(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['hrs_expanding']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hammer_range_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hammer_range_signals)


if __name__ == "__main__":
    test()
