"""Fibonacci wick rejection on closed candles."""

import pandas as pd
from numpy import maximum, minimum

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fibonacci_wick_rejection(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 365,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Check if any of five close-range retracement levels intersects a wick outside the real body."""
    positive(length=length)
    if any(
        verify_series(s, 1) is None
        for s in (
            open_,
            high,
            low,
            close,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    floor = lowest(close, length)
    span = highest(close, length) - floor
    top = maximum(close, open_)
    bottom = minimum(close, open_)
    support = (
        (low <= floor + 0.236 * span) & (bottom > floor + 0.236 * span)
        | (low <= floor + 0.382 * span) & (bottom > floor + 0.382 * span)
        | (low <= floor + 0.5 * span) & (bottom > floor + 0.5 * span)
        | (low <= floor + 0.618 * span) & (bottom > floor + 0.618 * span)
        | (low <= floor + 0.764 * span) & (bottom > floor + 0.764 * span)
    )
    resistance = (
        (high >= floor + 0.236 * span) & (top < floor + 0.236 * span)
        | (high >= floor + 0.382 * span) & (top < floor + 0.382 * span)
        | (high >= floor + 0.5 * span) & (top < floor + 0.5 * span)
        | (high >= floor + 0.618 * span) & (top < floor + 0.618 * span)
        | (high >= floor + 0.764 * span) & (top < floor + 0.764 * span)
    )
    table = pd.DataFrame(
        {
            "fibonacci_wick_rejection_floor": floor,
            "fibonacci_wick_rejection_span": span,
            "fibonacci_wick_rejection_support": support.astype(int),
            "fibonacci_wick_rejection_resistance": resistance.astype(int),
        },
        index=open_.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


fibonacci_wick_rejection.__doc__ = """
Name:
    Fibonacci Wick Rejection

Description:
    Check if any of five close-range retracement levels intersects a wick outside the
    real body.

Sources:
    Alerts on Fib levels by Mikey_Scali, Pine v4, revision 198403 (MPL-2.0).
    https://www.tradingview.com/script/QmqHStGf/

Formula:
    floor = lowest(close, length)
    span = highest(close, length) - floor
    top = maximum(close, open_)
    bottom = minimum(close, open_)
    support = (low <= floor + 0.236 * span) & (bottom > floor + 0.236 * span) | (low <=
    floor + 0.382 * span) & (bottom > floor + 0.382 * span) | (low <= floor + 0.5 *
    span) & (bottom > floor + 0.5 * span) | (low <= floor + 0.618 * span) & (bottom >
    floor + 0.618 * span) | (low <= floor + 0.764 * span) & (bottom > floor + 0.764 *
    span)
    resistance = (high >= floor + 0.236 * span) & (top < floor + 0.236 * span) | (high
    >= floor + 0.382 * span) & (top < floor + 0.382 * span) | (high >= floor + 0.5 *
    span) & (top < floor + 0.5 * span) | (high >= floor + 0.618 * span) & (top < floor +
    0.618 * span) | (high >= floor + 0.764 * span) & (top < floor + 0.764 * span)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    floor=0, span=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Check if any of five close-range retracement levels intersects a wick outside the
    real body.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 365.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fibonacci_wick_rejection_floor, fibonacci_wick_rejection_span, fibonacci_wick_rejection_support, fibonacci_wick_rejection_resistance.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    fibonacci_wick_rejection_floor:
        Current value of lowest(close, length).
    fibonacci_wick_rejection_span:
        Current value of highest(close, length) - floor.
    fibonacci_wick_rejection_support:
        1 when true, otherwise 0. (low <= floor + 0.236 * span) & (bottom > floor +
        0.236 * span) | (low <= floor + 0.382 * span) & (bottom > floor + 0.382 *
        span) | (low <= floor + 0.5 * span) & (bottom > floor + 0.5 * span) | (low
        <= floor + 0.618 * span) & (bottom > floor + 0.618 * span) | (low <= floor +
        0.764 * span) & (bottom > floor + 0.764 * span).
    fibonacci_wick_rejection_resistance:
        1 when true, otherwise 0. (high >= floor + 0.236 * span) & (top < floor +
        0.236 * span) | (high >= floor + 0.382 * span) & (top < floor + 0.382 *
        span) | (high >= floor + 0.5 * span) & (top < floor + 0.5 * span) | (high >=
        floor + 0.618 * span) & (top < floor + 0.618 * span) | (high >= floor +
        0.764 * span) & (top < floor + 0.764 * span).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fibonacci_wick_rejection_floor', 'fibonacci_wick_rejection_span', 'fibonacci_wick_rejection_support', 'fibonacci_wick_rejection_resistance']] = bta.fibonacci_wick_rejection(df['open'], df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.fibonacci_wick_rejection(length=366, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fibonacci_wick_rejection", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fibonacci_wick_rejection)


if __name__ == "__main__":
    test()
