"""Fractal Dimension Index for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fractal_dimension_index(
    close: pd.Series,
    length: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure path roughness inside each normalized price window. Larger values describe a more irregular path."""
    positive(length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Normalize each adjacent change by the same trailing high-low spread, sum Euclidean segments with horizontal step 1/length, then return 1 + log(2 times path)/log(2 times length).
    positive(length=length - 1)

    def dimension(block: np.ndarray) -> float:
        span = np.ptp(block)
        if span == 0:
            return np.nan
        distance = np.hypot(np.diff(block) / span, 1 / length).sum()
        return 1 + np.log(2 * distance) / np.log(2 * length)

    values = (close.rolling(length).apply(dimension, raw=True),)
    result = pd.DataFrame(dict(zip(["fdi_value"], values, strict=True)), index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


fractal_dimension_index.__doc__ = """
Name:
    Fractal Dimension Index

Description:
    Measure path roughness inside each normalized price window. Larger values describe a more
    irregular path.

Sources:
    Fractal Dimension Index by bjr117, Pine v5, revision 4312 (MPL-2.0).
    https://www.tradingview.com/script/Grr7TmFj-Fractal-Dimension-Index/

Formula:
    Normalize each adjacent change by the same trailing high-low spread, sum Euclidean
    segments with horizontal step 1/length, then return 1 + log(2 times path)/log(2 times
    length). This analytical version avoids the ambiguous loop history of the Pine script.
    Flat windows are undefined.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    Preserve initial missing values for comparisons.

Interpretation:
    Dimension estimate after length prices. Compare consecutive valid observations.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 30.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fdi_value. Empty input returns None. A prefix adds prefix_ before
    each column.

Column meaning + practical usage:
    fdi_value:
        Dimension estimate after length prices.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fdi_value']] = bta.fractal_dimension_index(df['close'])

    # Method 2: Inspect one output
    result = bta.fractal_dimension_index(df['close'])
    feature = result['fdi_value']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.fractal_dimension_index(length=32, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fractal_dimension_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fractal_dimension_index)


if __name__ == "__main__":
    test()
