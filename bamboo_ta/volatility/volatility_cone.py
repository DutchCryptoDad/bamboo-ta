"""Volatility Cone for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, positive_log, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volatility_cone(
    close: pd.Series,
    length: int = 20,
    horizon: int = 20,
    z: float = 1.96,
    smooth: int = 5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate a horizon-scaled price envelope at the observation time. No future rows are appended."""
    positive(length=length, horizon=horizon, smooth=smooth)
    bounded(z, 0)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Multiply population deviation of log returns by z times square root of horizon.
    width = z * np.sqrt(horizon) * deviation(positive_log(ratio(close, close.shift())), length)
    values = ema(close * np.exp(width), smooth), ema(close * np.exp(-width), smooth)
    result = pd.DataFrame(
        dict(zip(["cone_upper", "cone_lower"], values, strict=True)), index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volatility_cone.__doc__ = """
Name:
    Volatility Cone

Description:
    Estimate a horizon-scaled price envelope at the observation time. No future rows are
    appended.

Sources:
    Simple Volatility Cone by gunnjac, Pine v6, revision 214732 (MPL-2.0).
    https://www.tradingview.com/script/ezbE489n-Simple-Volatility-Cone/

Formula:
    Multiply population deviation of log returns by z times square root of horizon.
    Exponentiate both signs around the close and EMA-smooth each limit. Requires length plus
    one closes.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Smoothed positive projection. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 20.
    - horizon (int): Number of bars projected. Default is 20.
    - z (float): Number of deviations. Default is 1.96.
    - smooth (int): Smoothing period. Default is 5.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns cone_upper, cone_lower. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    cone_upper:
        Smoothed positive projection.
    cone_lower:
        Smoothed negative projection.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['cone_upper', 'cone_lower']] = bta.volatility_cone(df['close'])

    # Method 2: Inspect one output
    result = bta.volatility_cone(df['close'])
    feature = result['cone_upper']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.volatility_cone(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volatility_cone", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volatility_cone)


if __name__ == "__main__":
    test()
