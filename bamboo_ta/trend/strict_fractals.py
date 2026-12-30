"""Closed-bar Strict Fractals calculation."""

import pandas as pd
import numpy as np
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def strict_fractals(
    high: pd.Series,
    low: pd.Series,
    length: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Strict Fractals."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    if length not in (3, 5):
        raise ValueError("Expected 3 or 5 candles")
    # Compare the center against every neighbor in a three or five candle window. Reject ties
    # and publish on confirmation.
    radius = length // 2
    center_high = high.shift(radius)
    center_low = low.shift(radius)
    values = (
        np.logical_and.reduce(
            [center_high > high.shift(neighbor) for neighbor in range(length) if neighbor != radius]
        ),
        np.logical_and.reduce(
            [center_low < low.shift(neighbor) for neighbor in range(length) if neighbor != radius]
        ),
    )
    result = pd.DataFrame(dict(zip(["sf_top", "sf_bottom"], values, strict=True)), index=high.index)
    for column in ["sf_top", "sf_bottom"]:
        result[column] = result[column].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


strict_fractals.__doc__ = """
Name:
    Strict Fractals

Description:
    Compare the center against every neighbor in a three or five candle window. Reject ties
    and publish on confirmation.
    First non-missing values on the default reference path (one-based): sf_top=1, sf_bottom=1.

Sources:
    MLK Academy, Pine Script v5, archive 117857, revision 214655 (MPL-2.0).
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/ev1SEpeZ_MLK%20Academy%20_%20Structure%20Sniper.pine

Formula:
    Compare the center against every neighbor in a three or five candle window. Reject ties and publish on confirmation.

Availability:
    Leading missing rows on the default reference input: 0
    (sf_top, sf_bottom). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Only lengths 3 and 5 are valid. A top or bottom is confirmed one or two bars after its
    center, respectively. The first possible event is bar 3 or 5. Ties never qualify.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - length (int): Length in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sf_top, sf_bottom.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sf_top:
        One on the confirmation bar when the center high exceeds every neighboring high.
    sf_bottom:
        One on the confirmation bar when the center low is below every neighboring low.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['sf_top', 'sf_bottom']] = bta.strict_fractals(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.strict_fractals(length=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.strict_fractals(df['high'], df['low'])
    feature = result['sf_top']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("strict_fractals", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Apply offsets and fills only after checking the raw
    outputs. Missing values and inactive signal flags have different meanings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(strict_fractals)


if __name__ == "__main__":
    test()
