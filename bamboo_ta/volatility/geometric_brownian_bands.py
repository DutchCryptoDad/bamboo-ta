"""Closed-bar calculation for archive study 116489."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_stats import deviation, positive_log, ratio
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def geometric_brownian_bands(
    close: pd.Series,
    length: int = 20,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate geometric brownian bands."""
    positive(length=length)
    bounded(multiplier, 0)
    if length < 2:
        raise ValueError("At least two observations required")
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Exponential envelopes around mean price using scaled log return deviation.
    returns = positive_log(ratio(close, close.shift()))
    width = multiplier * deviation(returns, length - 1) * np.sqrt(length)
    gbm_mid = mean(close, length)
    gbm_upper = gbm_mid * np.exp(width)
    gbm_lower = gbm_mid * np.exp(-width)
    result = pd.DataFrame(
        {
            "gbm_mid": gbm_mid,
            "gbm_upper": gbm_upper,
            "gbm_lower": gbm_lower,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


geometric_brownian_bands.__doc__ = """
Name:
    Geometric Brownian Bands

Description:
    Closed-bar outputs for Geometric Brownian Motion Band.
    First finite candle on the reference path (one-based):
    gbm_mid=20, gbm_upper=20, gbm_lower=20.

Sources:
    earnSmartAlgorithm, Pine Script v4, archive 116489, revision 212919.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/dPUa0oqf_Geometric%20Brownian%20Motion%20Band.pine

Formula:
    Exponential envelopes around mean price using scaled log return deviation.

Availability:
    Leading missing rows on the default reference input: 19
    (gbm_mid, gbm_upper, gbm_lower). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gbm_mid, gbm_upper, gbm_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    gbm_mid:
        Calculation in local variables: mean(close, length)
    gbm_upper:
        Calculation in local variables: gbm_mid * np.exp(width)
    gbm_lower:
        Calculation in local variables: gbm_mid * np.exp(-width)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['gbm_mid', 'gbm_upper', 'gbm_lower']
    df[columns] = bta.geometric_brownian_bands(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.geometric_brownian_bands(length=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.geometric_brownian_bands(df['close'])
    feature = result['gbm_mid']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("geometric_brownian_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(geometric_brownian_bands)


if __name__ == "__main__":
    test()
