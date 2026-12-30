"""Closed-bar calculation for archive study 92967."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def price_volume_coherence(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    length: int = 20,
    equilibrium: float = 1.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate price volume coherence."""
    positive(length=length)
    bounded(equilibrium, -np.inf)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    volume = volume.astype(float)

    # Centered ratio of relative range to relative volume.
    span = high - low
    vavg = mean(volume, length)
    ravg = mean(span, length)
    v = ratio(volume, vavg).where(vavg > 0, 1)
    r = ratio(span, ravg).where(ravg > 0, 1)
    score = ratio(r, v).where(v > 0, 1)
    pv_coherence = 100 * (score - equilibrium)
    coherent_high = score > 1.5
    coherent_low = score < 0.7
    result = pd.DataFrame(
        {
            "pv_coherence": pv_coherence,
            "coherent_high": coherent_high.astype(int),
            "coherent_low": coherent_low.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


price_volume_coherence.__doc__ = """
Name:
    Price Volume Coherence

Description:
    Closed-bar outputs for Price Action & Volume Coherence Analyzer.
    First finite candle on the reference path (one-based):
    pv_coherence=1.
    Event or state columns: coherent_high, coherent_low.

Sources:
    alegorico, Pine Script v5, archive 92967, revision 183779.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/EFr5NavL_Price%20Action%20%26%20Volume%20Coherence%20Analyzer.pine

Formula:
    Centered ratio of relative range to relative volume.

Availability:
    Leading missing rows on the default reference input: 0
    (pv_coherence, coherent_high, coherent_low). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read pv_coherence alongside coherent_high on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - equilibrium (float): Equilibrium coefficient. Default is 1.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns pv_coherence, coherent_high, coherent_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    pv_coherence:
        Calculation in local variables: 100 * (score - equilibrium)
    coherent_high:
        One when score > 1.5, otherwise zero.
    coherent_low:
        One when score < 0.7, otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['pv_coherence', 'coherent_high', 'coherent_low']
    df[columns] = bta.price_volume_coherence(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.price_volume_coherence(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.price_volume_coherence(df['high'], df['low'], df['volume'])
    feature = result['pv_coherence']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("price_volume_coherence", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(price_volume_coherence)


if __name__ == "__main__":
    test()
