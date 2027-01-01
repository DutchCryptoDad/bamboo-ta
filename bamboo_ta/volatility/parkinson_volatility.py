"""Parkinson Volatility for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import positive_log, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import rescale
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def parkinson_volatility(
    high: pd.Series,
    low: pd.Series,
    length: int = 14,
    normalize: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Estimate per-bar volatility from intrabar log ranges without closing returns."""
    positive(length=length)
    if not isinstance(normalize, bool):
        raise ValueError("normalize must be a boolean")
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Take the square root of the mean squared log high-low ratio divided by four times ln 2.
    raw = np.sqrt(mean(positive_log(ratio(high, low)) ** 2, length) / (4 * np.log(2)))
    values = (rescale(raw, length) if normalize else raw,)
    result = pd.DataFrame(dict(zip(["park_volatility"], values, strict=True)), index=high.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


parkinson_volatility.__doc__ = """
Name:
    Parkinson Volatility

Description:
    Estimate per-bar volatility from intrabar log ranges without closing returns.

Sources:
    Parkinson's Volatility Estimator by Firedrops, Pine v5, revision 184034 (MPL-2.0).
    https://www.tradingview.com/script/EUN8fXVM-Parkinson-s-Volatility-Estimator/

Formula:
    Take the square root of the mean squared log high-low ratio divided by four times ln 2.
    Require length positive ranges. Optionally normalize against available rolling extrema.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Unannualized estimate or trailing min-max score, undefined for a constant normalization
    range. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - length (int): Primary observation window or period. Default is 14.
    - normalize (bool): Rescale to the trailing range. Default is False.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns park_volatility. Empty input returns None. A prefix adds prefix_
    before each column.

Column meaning + practical usage:
    park_volatility:
        Unannualized estimate or trailing min-max score, undefined for a constant normalization range.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['park_volatility']] = bta.parkinson_volatility(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.parkinson_volatility(df['high'], df['low'])
    feature = result['park_volatility']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.parkinson_volatility(normalize=True, length=10, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("parkinson_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(parkinson_volatility)


if __name__ == "__main__":
    test()
