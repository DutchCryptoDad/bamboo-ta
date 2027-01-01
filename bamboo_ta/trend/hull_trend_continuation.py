"""Hull Trend Continuation for closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_stats import hull as hma
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def hull_trend_continuation(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 93,
    fast: int = 50,
    multiplier: float = 2.0,
    reduction: float = 6.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect price reclaiming a fast Hull line in the direction of a slower line."""
    positive(length=length, fast=fast)
    bounded(multiplier, 0)
    bounded(reduction, 0)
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
    # Smooth HL2 and close separately.
    if reduction == 0:
        raise ValueError("reduction must be positive")
    price = (high + low) / 2
    slow_line = hma(price, length)
    fast_line = hma(close, fast)
    distance = multiplier * deviation(price, length)
    upper = slow_line + distance
    lower = slow_line - distance
    top = multiplier / reduction * deviation(upper, length)
    bottom = multiplier / reduction * deviation(lower, length)
    values = (
        slow_line,
        fast_line,
        upper,
        lower,
        upper + top,
        upper - top,
        lower + bottom,
        lower - bottom,
        (slow_line.diff() > 0) & cross_up(close - fast_line),
        (slow_line.diff() < 0) & cross_down(close - fast_line),
    )
    result = pd.DataFrame(
        dict(
            zip(
                [
                    "htc_slow",
                    "htc_fast",
                    "htc_upper",
                    "htc_lower",
                    "htc_upper_top",
                    "htc_upper_base",
                    "htc_lower_top",
                    "htc_lower_base",
                    "htc_buy",
                    "htc_sell",
                ],
                values,
                strict=True,
            )
        ),
        index=high.index,
    )
    for label in ["htc_buy", "htc_sell"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


hull_trend_continuation.__doc__ = """
Name:
    Hull Trend Continuation

Description:
    Detect price reclaiming a fast Hull line in the direction of a slower line.

Sources:
    Trend Continuation Signals [AlgoAlpha] by AlgoAlpha, Pine v5, revision 177856 (MPL-2.0).
    https://www.tradingview.com/script/91oMc2ib-Trend-Continuation-Signals-AlgoAlpha/

Formula:
    Smooth HL2 and close separately. Build nested population deviation bands over full
    windows. Crossings need both Hull averages and one prior slope.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Slow Hull line. Read flags on the bar that confirms the condition.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 93.
    - fast (int): Fast lookback. Default is 50.
    - multiplier (float): Width or scale coefficient. Default is 2.0.
    - reduction (float): Divisor for outer band thickness. Default is 6.0.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns htc_slow, htc_fast, htc_upper, htc_lower, htc_upper_top,
    htc_upper_base, htc_lower_top, htc_lower_base, htc_buy, htc_sell. Empty input returns
    None. A prefix adds prefix_ before each column.

Column meaning + practical usage:
    htc_slow:
        Slow Hull line.
    htc_fast:
        Fast Hull line.
    htc_upper:
        Upper envelope.
    htc_lower:
        Lower envelope.
    htc_upper_top:
        Upper outer band.
    htc_upper_base:
        Upper inner band.
    htc_lower_top:
        Lower inner band.
    htc_lower_base:
        Lower outer band.
    htc_buy:
        Upward continuation.
    htc_sell:
        Downward continuation.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['htc_slow', 'htc_fast', 'htc_upper', 'htc_lower', 'htc_upper_top', 'htc_upper_base', 'htc_lower_top', 'htc_lower_base', 'htc_buy', 'htc_sell']] = bta.hull_trend_continuation(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.hull_trend_continuation(df['high'], df['low'], df['close'])
    feature = result['htc_slow']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.hull_trend_continuation(length=95, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hull_trend_continuation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['htc_sell'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(hull_trend_continuation)


if __name__ == "__main__":
    test()
