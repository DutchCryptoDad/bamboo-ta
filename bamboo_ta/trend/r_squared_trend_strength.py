"""R Squared Trend Strength for closed candles."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema, hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def r_squared_trend_strength(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 9,
    lower: float = 0.3,
    upper: float = 0.45,
    smooth: int = 9,
    factor: float = 0.7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Separate the strength of a linear fit from the direction of a T3 smoother."""
    positive(length=length, smooth=smooth)
    bounded(lower, 0)
    bounded(upper, 0)
    bounded(factor, 0)
    if any(
        verify_series(series, 1) is None
        for series in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Square the correlation of HL2 with time over a complete window.
    positive(length=length - 1)
    bounded(lower, 0, 1)
    bounded(upper, lower, 1)
    axis = np.arange(min(length, len(close)), dtype=float)
    axis -= axis.mean()

    def strength(block: np.ndarray) -> float:
        centered = block - block.mean()
        scale = axis.dot(axis) * centered.dot(centered)
        return axis.dot(centered) ** 2 / scale if scale else np.nan

    fit = ((high + low) / 2).rolling(length).apply(strength, raw=True)
    active = hold(cross_up(fit - lower), cross_down(fit - upper)) > 0
    line = close
    for _ in range(3):
        primary = ema(line, smooth)
        line = primary + factor * (primary - ema(primary, smooth))
    direction = hold(active & (line.diff() > 0), active & (line.diff() < 0))
    values = (
        fit,
        active,
        direction,
        (direction > 0) & (direction.shift() < 0),
        (direction < 0) & (direction.shift() > 0),
    )
    result = pd.DataFrame(
        dict(
            zip(
                ["rst_squared", "rst_active", "rst_direction", "rst_long", "rst_short"],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["rst_active", "rst_direction", "rst_long", "rst_short"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


r_squared_trend_strength.__doc__ = """
Name:
    R Squared Trend Strength

Description:
    Separate the strength of a linear fit from the direction of a T3 smoother.

Sources:
    R-Squared Trend Strength and Direction [CHE] by chervolino, Pine v5, revision 225509 (MPL-2.0).
    https://www.tradingview.com/script/oMs0rDKa/

Formula:
    Square the correlation of HL2 with time over a complete window. Activate above a rising
    lower crossing and deactivate at a falling upper crossing. Retain the last active
    direction while inactive. Only reversals between known signs trigger.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Fit quality from 0 to 1. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 9.
    - lower (float): Activation threshold. Default is 0.3.
    - upper (float): Deactivation threshold. Default is 0.45.
    - smooth (int): Smoothing period. Default is 9.
    - factor (float): Adjustment coefficient. Default is 0.7.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rst_squared, rst_active, rst_direction, rst_long, rst_short. Empty
    input returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    rst_squared:
        Fit quality from 0 to 1.
    rst_active:
        Threshold latch.
    rst_direction:
        Last active T3 slope sign with zero before initialization.
    rst_long:
        Negative to positive reversal.
    rst_short:
        Positive to negative reversal.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rst_squared', 'rst_active', 'rst_direction', 'rst_long', 'rst_short']] = bta.r_squared_trend_strength(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.r_squared_trend_strength(df['high'], df['low'], df['close'])
    feature = result['rst_squared']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.r_squared_trend_strength(length=11, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("r_squared_trend_strength", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['rst_short'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(r_squared_trend_strength)


if __name__ == "__main__":
    test()
