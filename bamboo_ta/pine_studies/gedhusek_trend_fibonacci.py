"""Gedhusek trend fibonacci on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def gedhusek_trend_fibonacci(
    close: pd.Series,
    length: int = 50,
    smooth: int = 6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate inner retracement levels of a trailing close range beside a short weighted mean."""
    positive(length=length)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    peak = highest(close, length)
    floor = lowest(close, length)
    lower = floor + 0.382 * (peak - floor)
    upper = floor + 0.618 * (peak - floor)
    line = weighted(close, smooth)
    table = pd.DataFrame(
        {
            "gedhusek_trend_fibonacci_lower": lower,
            "gedhusek_trend_fibonacci_upper": upper,
            "gedhusek_trend_fibonacci_line": line,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


gedhusek_trend_fibonacci.__doc__ = """
Name:
    Gedhusek Trend Fibonacci

Description:
    Calculate inner retracement levels of a trailing close range beside a short weighted
    mean.

Sources:
    Gedhusek TrendFibonacci by Gedhusek, Pine v5, revision 2476 (MPL-2.0).
    https://www.tradingview.com/script/JhZujkH3-Gedhusek-TrendFibonacci/

Formula:
    peak = highest(close, length)
    floor = lowest(close, length)
    lower = floor + 0.382 * (peak - floor)
    upper = floor + 0.618 * (peak - floor)
    line = weighted(close, smooth)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    lower=0, upper=0, line=5.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Calculate inner retracement levels of a trailing close range beside a short weighted
    mean.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - smooth (int): Smooth in bars. Positive integer. Default is 6.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns gedhusek_trend_fibonacci_lower, gedhusek_trend_fibonacci_upper, gedhusek_trend_fibonacci_line.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    gedhusek_trend_fibonacci_lower:
        Current value of floor + 0.382 * (peak - floor).
    gedhusek_trend_fibonacci_upper:
        Current value of floor + 0.618 * (peak - floor).
    gedhusek_trend_fibonacci_line:
        Current value of weighted(close, smooth).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['gedhusek_trend_fibonacci_lower', 'gedhusek_trend_fibonacci_upper', 'gedhusek_trend_fibonacci_line']] = bta.gedhusek_trend_fibonacci(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.gedhusek_trend_fibonacci(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("gedhusek_trend_fibonacci", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(gedhusek_trend_fibonacci)


if __name__ == "__main__":
    test()
