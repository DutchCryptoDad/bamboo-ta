"""Closed-bar Statistical Reliability Index calculation for Expansion 004."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio, deviation
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def statistical_reliability_index(
    close: pd.Series,
    length: int = 50,
    return_weight: float = 0.4,
    bias_weight: float = 0.3,
    variation_weight: float = 0.3,
    percentile: float = 0.95,
    bias_scale: float = 1.5,
    variation_scale: float = 0.5,
    stability_length: int = 14,
    chop_threshold: float = 500.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Statistical Reliability Index."""
    positive(length=length, stability_length=stability_length)
    bounded(return_weight, 0)
    bounded(bias_weight, 0)
    bounded(variation_weight, 0)
    bounded(percentile, 0, 100)
    bounded(bias_scale, np.finfo(float).tiny)
    bounded(variation_scale, np.finfo(float).tiny)
    bounded(chop_threshold, 0)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)

    # Negate the weighted return percentile, normalized price bias and inverted relative
    # deviation. Interpolate between sample midpoints on a 0–100 scale and clamp at both ends.
    # At length 50 the default 0.95 selects the minimum.
    _returns = ratio(close, close.shift()) - 1
    # Pine places observations at the midpoints of equal probability bins.
    _position = min(length - 1, max(0.0, length * percentile / 100 - 0.5))
    _quantile = _returns.rolling(length).quantile(_position / max(1, length - 1))
    _bias = ratio(close, mean(close, length)) / bias_scale
    _cv = ratio(deviation(_returns, length), mean(_returns, length)) / variation_scale
    sri = -(return_weight * _quantile + bias_weight * _bias + variation_weight * (1 - _cv))
    sri_volatility = deviation(sri, stability_length)
    sri_chop = (sri_volatility > chop_threshold).astype(int)
    result = pd.DataFrame(
        {
            "sri": sri,
            "sri_volatility": sri_volatility,
            "sri_chop": sri_chop,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


statistical_reliability_index.__doc__ = """
Name:
    Statistical Reliability Index

Description:
    Negate the weighted return percentile, normalized price bias and inverted relative
    deviation. Interpolate between sample midpoints on a 0–100 scale and clamp at both ends.
    At length 50 the default 0.95 selects the minimum.
    First non-missing values on the default reference path (one-based): sri=51, sri_volatility=64, sri_chop=1.

Sources:
    RWCS_LTD, Pine Script v6, archive 123345, revision 221518 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ky2npxwn_Statistical%20Reliability%20Index%20%28SRI%29.pine

Formula:
    Negate the weighted return percentile, normalized price bias and inverted relative deviation. Interpolate between sample midpoints on a 0–100 scale and clamp at both ends. At length 50 the default 0.95 selects the minimum.

Availability:
    Leading missing rows on the default reference input: 50
    (sri); 63 (sri_volatility); 0 (sri_chop). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read sri alongside sri_volatility on the same row. The individual fields are described
    below.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - return_weight (float): Return weight. Default is 0.4.
    - bias_weight (float): Bias weight. Default is 0.3.
    - variation_weight (float): Variation weight. Default is 0.3.
    - percentile (float): Return percentile from 0 to 100. Default is 0.95.
    - bias_scale (float): Bias scale. Default is 1.5.
    - variation_scale (float): Variation scale. Default is 0.5.
    - stability_length (int): Stability length in bars. Default is 14.
    - chop_threshold (float): Dispersion threshold. Default is 500.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sri, sri_volatility, sri_chop.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sri:
        Calculation in local variables: -(return_weight * _quantile + bias_weight * _bias +
        variation_weight * (1 - _cv))
    sri_volatility:
        Calculation in local variables: deviation(sri, stability_length)
    sri_chop:
        Calculation in local variables: (sri_volatility > chop_threshold).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sri', 'sri_volatility', 'sri_chop']] = bta.statistical_reliability_index(df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.statistical_reliability_index(length=31, percentile=75.0, chop_threshold=3.0, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.statistical_reliability_index(df['close'])
    feature = result['sri']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("statistical_reliability_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(statistical_reliability_index)


if __name__ == "__main__":
    test()
