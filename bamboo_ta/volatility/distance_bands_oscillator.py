"""Closed-bar Distance Bands Oscillator calculation for Expansion 004."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, deviation, ema
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def distance_bands_oscillator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    band_length: int = 20,
    band_deviation: float = 2.0,
    keltner_length: int = 20,
    keltner_multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Distance Bands Oscillator."""
    positive(band_length=band_length, keltner_length=keltner_length)
    bounded(band_deviation, 0)
    bounded(keltner_multiplier, 0)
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

    # Subtract Bollinger rails from Keltner rails and divide by close. EMAs start with full
    # means of price and strict true range.
    _prior = close.shift()
    _tr = np.maximum(high, _prior) - np.minimum(low, _prior)
    _center = ema(close, keltner_length)
    _width = ema(_tr, keltner_length) * keltner_multiplier
    _base = mean(close, band_length)
    _dev = deviation(close, band_length) * band_deviation
    dbo_high = ratio((_center + _width) - (_base + _dev), close)
    dbo_low = ratio((_center - _width) - (_base - _dev), close)
    dbo_basis = ratio(_center - _base, close)
    result = pd.DataFrame(
        {
            "dbo_high": dbo_high,
            "dbo_low": dbo_low,
            "dbo_basis": dbo_basis,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


distance_bands_oscillator.__doc__ = """
Name:
    Distance Bands Oscillator

Description:
    Subtract Bollinger rails from Keltner rails and divide by close. EMAs start with full
    means of price and strict true range.
    First non-missing values on the default reference path (one-based): dbo_high=21, dbo_low=21, dbo_basis=20.

Sources:
    kingthies, Pine Script v5, archive 82335, revision 170743 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/2nagARgZ_Distance%20Bands%20Oscillator_KT.pine

Formula:
    Subtract Bollinger rails from Keltner rails and divide by close. EMAs start with full means of price and strict true range.

Availability:
    Leading missing rows on the default reference input: 20
    (dbo_high, dbo_low); 19 (dbo_basis). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read dbo_high alongside dbo_low on the same row. The individual fields are described
    below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - band_length (int): Band length in bars. Default is 20.
    - band_deviation (float): Population deviation factor. Default is 2.0.
    - keltner_length (int): Keltner length in bars. Default is 20.
    - keltner_multiplier (float): True range factor. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dbo_high, dbo_low, dbo_basis.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dbo_high:
        Calculation in local variables: ratio(_center + _width - (_base + _dev), close)
    dbo_low:
        Calculation in local variables: ratio(_center - _width - (_base - _dev), close)
    dbo_basis:
        Calculation in local variables: ratio(_center - _base, close)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dbo_high', 'dbo_low', 'dbo_basis']] = bta.distance_bands_oscillator(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.distance_bands_oscillator(band_length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.distance_bands_oscillator(df['high'], df['low'], df['close'])
    feature = result['dbo_high']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("distance_bands_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(distance_bands_oscillator)


if __name__ == "__main__":
    test()
