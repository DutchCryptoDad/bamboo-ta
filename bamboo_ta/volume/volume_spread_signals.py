"""Independent calculation for archive study 125974."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import rank, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_spread_signals(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    high_rank: float = 85.0,
    medium_rank: float = 40.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volume spread signals at candle close."""
    positive(length=length)
    bounded(high_rank, 0, 100)
    bounded(medium_rank, 0, 100)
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

    if not 1 <= medium_rank <= 70 or not medium_rank < high_rank:
        raise ValueError("medium_rank must be 1..70 and below high_rank")
    # Rank volume and classify closes above or below the midpoint of the range extended by the
    # prior close.
    position = rank(volume, length)
    top = np.maximum(high, close.shift())
    bottom = np.minimum(low, close.shift())
    bear = ratio(top - close, top - bottom)
    large = position >= high_rank
    medium = (position >= medium_rank) & ~large
    vsa_up = large & (bear < 0.5)
    vsa_down = large & (bear > 0.5)
    vsa_mid_up = medium & (bear < 0.5)
    vsa_mid_down = medium & (bear > 0.5)
    result = pd.DataFrame(
        {
            "vsa_up": vsa_up.astype(int),
            "vsa_down": vsa_down.astype(int),
            "vsa_mid_up": vsa_mid_up.astype(int),
            "vsa_mid_down": vsa_mid_down.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_spread_signals.__doc__ = """
Name:
    Volume on bar VSA - signal

Description:
    The high tier includes its threshold. Equal buying and selling pressure gives no
    signal.
    Earliest meaningful default value or event on a dense series: candle 51.

Sources:
    Alex_Dyuk, Pine Script v4, archive 125974, revision 224770.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nj1pPkYg_Volume%20on%20bar%20VSA%20-%20signal.pine

Formula:
    Rank volume and classify closes above or below the midpoint of the range
    extended by the prior close.

Availability:
    Leading missing rows on the default reference input: 0
    (vsa_up, vsa_down, vsa_mid_up, vsa_mid_down). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read vsa_up alongside vsa_down on the same row. The individual fields are described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - high_rank (float): High volume percentile. Default is 85.0.
    - medium_rank (float): Medium volume percentile. Default is 40.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsa_up, vsa_down, vsa_mid_up, vsa_mid_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vsa_up:
        One when large & (bear < 0.5), otherwise zero.
    vsa_down:
        One when large & (bear > 0.5), otherwise zero.
    vsa_mid_up:
        One when medium & (bear < 0.5), otherwise zero.
    vsa_mid_down:
        One when medium & (bear > 0.5), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vsa_up', 'vsa_down', 'vsa_mid_up', 'vsa_mid_down']
    df[columns] = bta.volume_spread_signals(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volume_spread_signals(length=20, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volume_spread_signals(df['high'], df['low'], df['close'], df['volume'])
    feature = result['vsa_up']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_spread_signals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_spread_signals)


if __name__ == "__main__":
    test()
