"""Independent calculation based on Cumulative Volume Delta by Ankit_1618."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def cumulative_volume_delta(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate directional volume from candle geometry."""
    positive(length=length)
    # Split wick volume equally and assign body volume by direction. Smooth each side, subtract
    # sells from buys and smooth the stronger side again.
    required = 1
    open_ = verify_series(open_, required)
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    volume = verify_series(volume, required)
    if open_ is None or high is None or low is None or close is None or volume is None:
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    span = high - low
    body = (close - open_) / span.where(span > 0)

    def smooth(values: pd.Series) -> pd.Series:
        return values.ewm(span=length, adjust=False, ignore_na=True).mean()

    buy = smooth(volume * (1 + body) / 2)
    sell = smooth(volume * (1 - body) / 2)
    result = pd.DataFrame(
        {
            "cvd_buy": buy,
            "cvd_sell": sell,
            "cvd_strength": smooth(np.maximum(buy, sell)),
            "cvd": buy - sell,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


cumulative_volume_delta.__doc__ = """
Name:
    Cumulative Volume Delta

Description:
    Estimate directional volume from candle geometry. The first nonzero range seeds both EMAs. Missing or zero ranges skip the volume update.

Sources:
    Ankit_1618, Cumulative Volume Delta, Pine Script v4, revision 222606.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/lsDHdn0H_Cumulative%20Volume%20Delta.pine

Formula:
    Split wick volume equally and assign body volume by direction. Smooth each side, subtract sells from buys and smooth the stronger side again.

Availability:
    Leading missing rows on the default reference input: 0
    (cvd_buy, cvd_sell, cvd_strength, cvd). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read cvd_buy, cvd_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): EMA period for both stages. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cvd_buy, cvd_sell, cvd_strength, cvd.
    Returns None for fewer than 1 rows.

Column meaning + practical usage:
    cvd_buy:
        Calculation in local variables: smooth(volume * (1 + body) / 2)
    cvd_sell:
        Calculation in local variables: smooth(volume * (1 - body) / 2)
    cvd_strength:
        Calculation in local variables: smooth(np.maximum(buy, sell))
    cvd:
        Calculation in local variables: buy - sell

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['cvd_buy', 'cvd_sell', 'cvd_strength', 'cvd']
    df[columns] = bta.cumulative_volume_delta(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join with distinct labels
    result = bta.cumulative_volume_delta(df['open'], df['high'], df['low'], df['close'], df['volume'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.cumulative_volume_delta(length=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_cvd_buy']

    # Method 4: Select an individual output
    result = bta.cumulative_volume_delta(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['cvd_buy']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("cumulative_volume_delta", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Each value uses only information available at candle close.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(cumulative_volume_delta)


if __name__ == "__main__":
    test()
