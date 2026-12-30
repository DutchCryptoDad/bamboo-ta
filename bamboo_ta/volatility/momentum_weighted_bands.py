"""Momentum Weighted Bands for closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import deviation, rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema, hold
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_weighted_bands(
    close: pd.Series,
    length: int = 20,
    window: int = 50,
    basis_length: int = 20,
    deviation_length: int = 30,
    minimum: float = 1.5,
    maximum: float = 2.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Expand a price envelope according to the rank of smoothed RSI residuals."""
    positive(
        length=length, window=window, basis_length=basis_length, deviation_length=deviation_length
    )
    bounded(minimum, 0)
    bounded(maximum, 0)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Rank the EMA of RSI minus its EMA against previous residuals.
    bounded(maximum, minimum)
    strength = rsi(close, length)
    residual = ema(strength - ema(strength, length), length)
    percentile = (residual.rolling(window + 1).rank(method="max") - 1) / window
    center = ema(close, basis_length)
    width = deviation(center, deviation_length) * (minimum + (maximum - minimum) * percentile)
    values = (
        center + width,
        center,
        center - width,
        hold(close > center + width, close < center - width),
    )
    result = pd.DataFrame(
        dict(zip(["mwb_upper", "mwb_center", "mwb_lower", "mwb_direction"], values, strict=True)),
        index=close.index,
    )
    for label in ["mwb_direction"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_weighted_bands.__doc__ = """
Name:
    Momentum Weighted Bands

Description:
    Expand a price envelope according to the rank of smoothed RSI residuals.

Sources:
    Momentum Weighted Bands | NAL by NordicAlphaLab, Pine v6, revision 191028 (MPL-2.0).
    https://www.tradingview.com/script/KXfWgB3g-Momentum-Weighted-Bands-NAL/

Formula:
    Rank the EMA of RSI minus its EMA against previous residuals. Interpolate the width
    multiplier and apply it to population deviation of the price EMA. Wait for the complete
    rank and deviation windows.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Upper adaptive band. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 20.
    - window (int): Secondary trailing window. Default is 50.
    - basis_length (int): EMA period for the band center. Default is 20.
    - deviation_length (int): Deviation window. Default is 30.
    - minimum (float): Minimum width multiplier. Default is 1.5.
    - maximum (float): Maximum width multiplier. Default is 2.5.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mwb_upper, mwb_center, mwb_lower, mwb_direction. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    mwb_upper:
        Upper adaptive band.
    mwb_center:
        EMA basis.
    mwb_lower:
        Lower adaptive band.
    mwb_direction:
        Most recent breakout sign or zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mwb_upper', 'mwb_center', 'mwb_lower', 'mwb_direction']] = bta.momentum_weighted_bands(df['close'])

    # Method 2: Inspect one output
    result = bta.momentum_weighted_bands(df['close'])
    feature = result['mwb_upper']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.momentum_weighted_bands(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_weighted_bands", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['mwb_direction'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_weighted_bands)


if __name__ == "__main__":
    test()
