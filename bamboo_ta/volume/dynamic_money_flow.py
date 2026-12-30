"""Closed-bar calculation for archive study 121471."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dynamic_money_flow(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate dynamic money flow."""
    positive(length=length)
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

    # Volume-normalized Wilder average of close change and residual true range pressure.
    top = np.maximum(high, close.shift())
    bottom = np.minimum(low, close.shift())
    span = top - bottom
    alpha = ratio(close.diff(), span).mask(span == 0, 0)
    residual = ratio(2 * close - top - bottom, span).mask(span == 0, 0)
    dmf = ratio(
        seeded_rma(volume * (alpha + (1 - alpha.abs()) * residual), length),
        seeded_rma(volume, length),
    )
    result = pd.DataFrame(
        {
            "dmf": dmf,
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dynamic_money_flow.__doc__ = """
Name:
    Dynamic Money Flow

Description:
    Closed-bar outputs for Dynamic Money Flow with color switch  [aamonkey].
    First finite candle on the reference path (one-based):
    dmf=21.

Sources:
    aamonkey, Pine Script v4, archive 121471, revision 219181.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/iwpsd6lr_Dynamic%20Money%20Flow%20with%20color%20switch%20%20%5Baamonkey%5D.pine

Formula:
    Volume-normalized Wilder average of close change and residual true range pressure.

Availability:
    Leading missing rows on the default reference input: 20
    (dmf). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use dmf as the Dynamic Money Flow output. Compare consecutive valid observations on the
    original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dmf.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dmf:
        Calculation in local variables: ratio(seeded_rma(volume * (alpha + (1 - alpha.abs()) *
        residual), length), seeded_rma(volume, length))

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['dmf']
    df[columns] = bta.dynamic_money_flow(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.dynamic_money_flow(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.dynamic_money_flow(df['high'], df['low'], df['close'], df['volume'])
    feature = result['dmf']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dynamic_money_flow", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dynamic_money_flow)


if __name__ == "__main__":
    test()
