"""Independent calculation for archive study 4873."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import positive_log, ratio
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def per_volume_price_impact(
    high: pd.Series,
    low: pd.Series,
    volume: pd.Series,
    logarithmic: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate per volume price impact at candle close."""
    if not isinstance(logarithmic, (bool, np.bool_)):
        raise ValueError("logarithmic must be boolean")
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

    # Measure high minus low per unit of volume, optionally using the natural logarithm.
    impact = ratio(high - low, volume)
    price_impact = positive_log(impact) if logarithmic else impact
    result = pd.DataFrame(
        {
            "price_impact": price_impact,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


per_volume_price_impact.__doc__ = """
Name:
    Per Volume Price Impact

Description:
    Zero volume is undefined. A flat range is zero only in raw mode. This is a
    candle proxy.
    Earliest meaningful default value or event on a dense series: candle 1.

Sources:
    Yuhui_w, Pine Script v5, archive 4873, revision 4887.
    https://www.tradingview.com/script/5V9MbCEG-Per-Volume-Price-Impact/

Formula:
    Measure high minus low per unit of volume, optionally using the natural
    logarithm.

Availability:
    Leading missing rows on the default reference input: 0
    (price_impact). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Use price_impact as the Per Volume Price Impact output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - volume (pd.Series): Candle volume values.
    - logarithmic (bool): Apply the natural logarithm. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns price_impact.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    price_impact:
        Calculation in local variables: positive_log(impact) if logarithmic else impact

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['price_impact']
    df[columns] = bta.per_volume_price_impact(df['high'], df['low'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.per_volume_price_impact(logarithmic=False, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.per_volume_price_impact(df['high'], df['low'], df['volume'])
    feature = result['price_impact']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("per_volume_price_impact", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(per_volume_price_impact)


if __name__ == "__main__":
    test()
