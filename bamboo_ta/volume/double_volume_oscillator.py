"""Closed-bar calculation for archive study 91981."""

import pandas as pd

from bamboo_ta._pine_stats import ema
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def double_volume_oscillator(
    volume: pd.Series,
    fast: int = 50,
    slow: int = 200,
    fast2: int = 20,
    slow2: int = 100,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate double volume oscillator."""
    positive(fast=fast, slow=slow, fast2=fast2, slow2=slow2)
    if any(verify_series(x, 1) is None for x in (volume,)):
        return None
    volume = volume.astype(float)

    # Two independent absolute EMA spreads of volume.
    dvo_first = ema(volume, fast) - ema(volume, slow)
    dvo_second = ema(volume, fast2) - ema(volume, slow2)
    result = pd.DataFrame(
        {
            "dvo_first": dvo_first,
            "dvo_second": dvo_second,
        },
        index=volume.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


double_volume_oscillator.__doc__ = """
Name:
    Double Volume Oscillator

Description:
    Closed-bar outputs for Double Volume Oscillator.
    First finite candle on the reference path (one-based):
    dvo_first=200, dvo_second=100.

Sources:
    Naji_EL_HAJJ_HASSAN, Pine Script v5, archive 91981, revision 182572.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/DBm9wVBj_Double%20Volume%20Oscillator.pine

Formula:
    Two independent absolute EMA spreads of volume.

Availability:
    Leading missing rows on the default reference input: 199
    (dvo_first); 99 (dvo_second). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read dvo_first alongside dvo_second on the same row. The individual fields are described
    below.

Parameters:
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Default is 50.
    - slow (int): Slow in bars. Default is 200.
    - fast2 (int): Fast2 in bars. Default is 20.
    - slow2 (int): Slow2 in bars. Default is 100.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dvo_first, dvo_second.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dvo_first:
        Calculation in local variables: ema(volume, fast) - ema(volume, slow)
    dvo_second:
        Calculation in local variables: ema(volume, fast2) - ema(volume, slow2)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dvo_first', 'dvo_second']
    df[columns] = bta.double_volume_oscillator(df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.double_volume_oscillator(fast=52, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.double_volume_oscillator(df['volume'])
    feature = result['dvo_first']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("double_volume_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(double_volume_oscillator)


if __name__ == "__main__":
    test()
