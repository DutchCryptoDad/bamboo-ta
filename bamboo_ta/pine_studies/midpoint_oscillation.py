"""Midpoint oscillation on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def midpoint_oscillation(
    high: pd.Series,
    low: pd.Series,
    fast: int = 5,
    slow: int = 15,
    length: int = 200,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Normalize midpoint changes by the current midpoint. Smooth long-horizon extremes to provide context."""
    positive(fast=fast)
    positive(slow=slow)
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    price = (high + low) / 2
    quick = 100 * ratio(price - lag(price, fast), price)
    long_move = 100 * ratio(price - lag(price, slow), price)
    signal = mean(long_move, 5)
    upper = mean(highest(long_move, length), 10)
    lower = mean(lowest(long_move, length), 10)
    table = pd.DataFrame(
        {
            "midpoint_oscillation_quick": quick,
            "midpoint_oscillation_long_move": long_move,
            "midpoint_oscillation_signal": signal,
            "midpoint_oscillation_upper": upper,
            "midpoint_oscillation_lower": lower,
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


midpoint_oscillation.__doc__ = """
Name:
    Midpoint Oscillation

Description:
    Normalize midpoint changes by the current midpoint. Smooth long-horizon extremes to
    provide context.

Sources:
    Oscillation Percentage by philipesantiago, Pine v1, revision 215003 (MPL-2.0).
    https://www.tradingview.com/script/fCseb2ea/

Formula:
    price = (high + low) / 2
    quick = 100 * ratio(price - lag(price, fast), price)
    long_move = 100 * ratio(price - lag(price, slow), price)
    signal = mean(long_move, 5)
    upper = mean(highest(long_move, length), 10)
    lower = mean(lowest(long_move, length), 10)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=5, long_move=15, signal=19, upper=24, lower=24.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Normalize midpoint changes by the current midpoint. Smooth long-horizon extremes to
    provide context.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - fast (int): Fast in bars. Positive integer. Default is 5.
    - slow (int): Slow in bars. Positive integer. Default is 15.
    - length (int): Length in bars. Positive integer. Default is 200.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns midpoint_oscillation_quick, midpoint_oscillation_long_move, midpoint_oscillation_signal, midpoint_oscillation_upper, midpoint_oscillation_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    midpoint_oscillation_quick:
        Current value of 100 * ratio(price - lag(price, fast), price).
    midpoint_oscillation_long_move:
        Current value of 100 * ratio(price - lag(price, slow), price).
    midpoint_oscillation_signal:
        Current value of mean(long_move, 5).
    midpoint_oscillation_upper:
        Current value of mean(highest(long_move, length), 10).
    midpoint_oscillation_lower:
        Current value of mean(lowest(long_move, length), 10).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['midpoint_oscillation_quick', 'midpoint_oscillation_long_move', 'midpoint_oscillation_signal', 'midpoint_oscillation_upper', 'midpoint_oscillation_lower']] = bta.midpoint_oscillation(df['high'], df['low'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.midpoint_oscillation(fast=6, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("midpoint_oscillation", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(midpoint_oscillation)


if __name__ == "__main__":
    test()
