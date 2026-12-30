"""Independent calculation for archive study 96713."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_range_imbalance(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 50,
    volume_mult: float = 1.618,
    range_mult: float = 1.272,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volume range imbalance at candle close."""
    positive(length=length)
    bounded(volume_mult, 0)
    bounded(range_mult, 0)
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

    if length < 10:
        raise ValueError("length must be at least 10")
    # Compare volume to its mean and candle width to Wilder ATR. Split anomalies by the closing
    # position.
    width = high - low
    location = ratio(close - low, width)
    large = volume > volume.rolling(length).mean() * volume_mult
    anomaly = large & (width < chart_atr(high, low, close, length) * range_mult)
    imbalance_bull = anomaly & (location >= 0.5)
    imbalance_bear = anomaly & (location < 0.5)
    hidden_activity = (width.diff() < 0) & (volume.diff() > 0) & ~anomaly
    result = pd.DataFrame(
        {
            "imbalance_bull": imbalance_bull.astype(int),
            "imbalance_bear": imbalance_bear.astype(int),
            "hidden_activity": hidden_activity.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_range_imbalance.__doc__ = """
Name:
    Volume vs Range  Imbalance Detector

Description:
    Anomalies start after the ATR seed. Hidden activity requires rising volume and
    shrinking range outside anomalies.
    Earliest meaningful default value or event on a dense series: candle 2.

Sources:
    biokon70, Pine Script v5, archive 96713, revision 188432.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/IEF92YFI_Volume%20vs%20Range%20%20Imbalance%20Detector.pine

Formula:
    Compare volume to its mean and candle width to Wilder ATR. Split anomalies by
    the closing position.

Availability:
    Leading missing rows on the default reference input: 0
    (imbalance_bull, imbalance_bear, hidden_activity). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read imbalance_bull, imbalance_bear as directional conditions. Check the preceding candle
    to distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Calculation window. Default is 50.
    - volume_mult (float): Volume threshold multiplier. Default is 1.618.
    - range_mult (float): Range threshold multiplier. Default is 1.272.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns imbalance_bull, imbalance_bear, hidden_activity.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    imbalance_bull:
        One when anomaly & (location >= 0.5), otherwise zero.
    imbalance_bear:
        One when anomaly & (location < 0.5), otherwise zero.
    hidden_activity:
        One when (width.diff() < 0) & (volume.diff() > 0) & ~anomaly, otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['imbalance_bull', 'imbalance_bear', 'hidden_activity']
    df[columns] = bta.volume_range_imbalance(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.volume_range_imbalance(length=20, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volume_range_imbalance(df['high'], df['low'], df['close'], df['volume'])
    feature = result['imbalance_bull']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_range_imbalance", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_range_imbalance)


if __name__ == "__main__":
    test()
