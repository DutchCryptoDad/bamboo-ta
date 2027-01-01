"""Closed-candle Jon Andersen Standard Error Bands calculations."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def jon_andersen_standard_error_bands(
    high: pd.Series,
    low: pd.Series,
    length: int = 21,
    smooth: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Follow a least squares trend with bands derived from residual standard error."""
    positive(length=length)
    positive(smooth=smooth)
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
    if length < 3:
        raise ValueError("length must be at least three")
    x = (high + low) * 0.5
    end = np.full(len(x), np.nan)
    err = end.copy()
    if len(x) > length + 1:
        t = np.arange(length) - (length - 1) / 2
        blocks = np.lib.stride_tricks.sliding_window_view(x.to_numpy(), length)
        for start in range(2, len(blocks), 256):
            block = blocks[start : start + 256]
            center = block.mean(axis=1)
            slope = np.vecdot(block, t) / (t @ t)
            pos = slice(start + length - 1, start + length - 1 + len(block))
            end[pos] = center + slope * t[-1]
            err[pos] = np.sqrt(
                ((block - center[:, None] - slope[:, None] * t) ** 2).sum(axis=1) / (length - 2)
            )
    line = mean(pd.Series(end, index=x.index), smooth)
    width = 2 * mean(pd.Series(err, index=x.index), smooth)
    delta = line.diff()
    values = (
        line,
        line + width,
        line - width,
        (delta > 0) & (delta.shift() < 0),
        (delta < 0) & (delta.shift() > 0),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["jase_mid", "jase_upper", "jase_lower", "jase_long", "jase_short"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["jase_long", "jase_short"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


jon_andersen_standard_error_bands.__doc__ = """
Name:
    Jon Andersen Standard Error Bands

Description:
    Follow a least squares trend with bands derived from residual standard error.

Sources:
    [blackcat] L1 Jon Andersen Standard Error Bands by blackcat1402, Pine v5, revision 178470 (MPL-2.0).
    https://www.tradingview.com/script/9XFzN3Ad/

Formula:
    Fit midpoint against bar position. After index length, smooth fitted endpoints and twice
    the residual standard error with length minus two degrees of freedom. Require smooth
    eligible fits before reporting turns.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Smoothed fitted price. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - length (int): Main lookback in bars. Default is 21.
    - smooth (int): Smoothing window. Default is 3.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns jase_mid, jase_upper, jase_lower, jase_long, jase_short. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    jase_mid:
        Smoothed fitted price.
    jase_upper:
        Upper error band.
    jase_lower:
        Lower error band.
    jase_long:
        Confirmed upward turn.
    jase_short:
        Confirmed downward turn.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['jase_mid', 'jase_upper', 'jase_lower', 'jase_long', 'jase_short']] = bta.jon_andersen_standard_error_bands(df['high'], df['low'])

    # Method 2: Inspect one output
    result = bta.jon_andersen_standard_error_bands(df['high'], df['low'])
    feature = result['jase_mid']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.jon_andersen_standard_error_bands(length=23, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jon_andersen_standard_error_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(jon_andersen_standard_error_bands)


if __name__ == "__main__":
    test()
