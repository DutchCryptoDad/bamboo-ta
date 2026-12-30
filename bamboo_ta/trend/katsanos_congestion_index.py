"""Independent calculation for archive study 108852."""

import pandas as pd

from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def katsanos_congestion_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 15,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate katsanos congestion index at candle close."""
    positive(length=length, smooth=smooth)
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

    # Divide percentage change over length minus one intervals by the relative channel span.
    # Seed the EMA with the mean of the first smooth observed ratios.
    bottom = low.rolling(length).min()
    width = high.rolling(length).max() - bottom
    prior = close.shift(length - 1)
    roc = 100 * ratio(close - prior, prior)
    congestion = ema(ratio(roc, ratio(width, bottom + 0.01) + 1e-6), smooth)
    result = pd.DataFrame(
        {
            "congestion": congestion,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


katsanos_congestion_index.__doc__ = """
Name:
    Congestion Index by Katsanos

Description:
    Preserve the source offsets of 0.01 in the price scale and 0.000001 in the
    relative range.
    Earliest meaningful default value or event on a dense series: candle 17.

Sources:
    ceyhun, Pine Script v4, archive 108852, revision 203409.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/V7e88j8Y_Congestion%20Index%20by%20Katsanos.pine

Formula:
    Divide percentage change over length minus one intervals by the relative channel
    span. Seed the EMA with the mean of the first smooth observed ratios.

Availability:
    Leading missing rows on the default reference input: 16
    (congestion). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use congestion as the Congestion Index by Katsanos output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Calculation window. Default is 15.
    - smooth (int): Smoothing window. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns congestion.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    congestion:
        Calculation in local variables: ema(ratio(roc, ratio(width, bottom + 0.01) + 1e-06),
        smooth)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['congestion']
    df[columns] = bta.katsanos_congestion_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.katsanos_congestion_index(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.katsanos_congestion_index(df['high'], df['low'], df['close'])
    feature = result['congestion']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("katsanos_congestion_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(katsanos_congestion_index)


if __name__ == "__main__":
    test()
