"""Momentum Bias Index for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_stats import hull as hma
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_bias_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    bias: int = 5,
    smooth: int = 10,
    window: int = 30,
    multiplier: float = 3.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect an exceptional directional impulse beginning to reverse."""
    positive(length=length, bias=bias, smooth=smooth, window=window)
    bounded(multiplier, 0)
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
    # Divide momentum by EMA range.
    change = 100 * ratio(close.diff(length), ema(high - low, length))
    up = hma(change.clip(lower=0).rolling(bias).sum(), smooth).clip(lower=0)
    down = hma((-change).clip(lower=0).rolling(bias).sum(), smooth).clip(lower=0)
    mid = (up + down) / 2
    limit = ema(mid, window) + multiplier * deviation(mid, window)
    values = (
        up,
        down,
        limit,
        cross_down(down.diff()) & (down > limit) & (down > up),
        cross_down(up.diff()) & (up > limit) & (up > down),
    )
    result = pd.DataFrame(
        dict(
            zip(["mbi_up", "mbi_down", "mbi_boundary", "mbi_bull", "mbi_bear"], values, strict=True)
        ),
        index=high.index,
    )
    for label in ["mbi_bull", "mbi_bear"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


momentum_bias_index.__doc__ = """
Name:
    Momentum Bias Index

Description:
    Detect an exceptional directional impulse beginning to reverse.

Sources:
    Momentum Bias Index [AlgoAlpha] by AlgoAlpha, Pine v5, revision 225502 (MPL-2.0).
    https://www.tradingview.com/script/oMZKratR-Momentum-Bias-Index-AlgoAlpha/

Formula:
    Divide momentum by EMA range. Sum positive and negative magnitudes separately, then Hull-
    smooth each and floor at zero. Compare turning points with an EMA plus deviation boundary
    once the window fills.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    EMAs start at the first valid observation. Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Positive bias. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 10.
    - bias (int): Directional sum window. Default is 5.
    - smooth (int): Smoothing period. Default is 10.
    - window (int): Secondary trailing window. Default is 30.
    - multiplier (float): Width or scale coefficient. Default is 3.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mbi_up, mbi_down, mbi_boundary, mbi_bull, mbi_bear. Empty input
    returns None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    mbi_up:
        Positive bias.
    mbi_down:
        Negative bias magnitude.
    mbi_boundary:
        Impulse boundary.
    mbi_bull:
        Downward pressure peaks.
    mbi_bear:
        Upward pressure peaks.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mbi_up', 'mbi_down', 'mbi_boundary', 'mbi_bull', 'mbi_bear']] = bta.momentum_bias_index(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.momentum_bias_index(df['high'], df['low'], df['close'])
    feature = result['mbi_up']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.momentum_bias_index(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_bias_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['mbi_bear'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_bias_index)


if __name__ == "__main__":
    test()
