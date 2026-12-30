"""Fibonacci ghost cloud on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def fibonacci_ghost_cloud(
    high: pd.Series,
    length: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Average the highest highs and lowest highs across eleven Fibonacci windows. Both bounds deliberately use highs."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (high,)):
        return None
    high = high.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    upper = (
        highest(high, length)
        + highest(high, 5)
        + highest(high, 8)
        + highest(high, 13)
        + highest(high, 21)
        + highest(high, 34)
        + highest(high, 55)
        + highest(high, 89)
        + highest(high, 144)
        + highest(high, 233)
        + highest(high, 377)
    ) / 11
    lower = (
        lowest(high, length)
        + lowest(high, 5)
        + lowest(high, 8)
        + lowest(high, 13)
        + lowest(high, 21)
        + lowest(high, 34)
        + lowest(high, 55)
        + lowest(high, 89)
        + lowest(high, 144)
        + lowest(high, 233)
        + lowest(high, 377)
    ) / 11
    table = pd.DataFrame(
        {"fibonacci_ghost_cloud_upper": upper, "fibonacci_ghost_cloud_lower": lower},
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


fibonacci_ghost_cloud.__doc__ = """
Name:
    Fibonacci Ghost Cloud

Description:
    Average the highest highs and lowest highs across eleven Fibonacci windows. Both
    bounds deliberately use highs.

Sources:
    Fibonacci Ghost Cloud by cryptofilio, Pine v5, revision 4785 (MPL-2.0).
    https://www.tradingview.com/script/cpEhMXml-Fibonacci-Ghost-Cloud/

Formula:
    upper = (highest(high, length) + highest(high, 5) + highest(high, 8) + highest(high,
    13) + highest(high, 21) + highest(high, 34) + highest(high, 55) + highest(high, 89)
    + highest(high, 144) + highest(high, 233) + highest(high, 377)) / 11
    lower = (lowest(high, length) + lowest(high, 5) + lowest(high, 8) + lowest(high, 13)
    + lowest(high, 21) + lowest(high, 34) + lowest(high, 55) + lowest(high, 89) +
    lowest(high, 144) + lowest(high, 233) + lowest(high, 377)) / 11

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=0, lower=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Average the highest highs and lowest highs across eleven Fibonacci windows. Both
    bounds deliberately use highs.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - length (int): Length in bars. Positive integer. Default is 2.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fibonacci_ghost_cloud_upper, fibonacci_ghost_cloud_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    fibonacci_ghost_cloud_upper:
        Current value of (highest(high, length) + highest(high, 5) + highest(high,
        8) + highest(high, 13) + highest(high, 21) + highest(high, 34) +
        highest(high, 55) + highest(high, 89) + highest(high, 144) + highest(high,
        233) + highest(high, 377)) / 11.
    fibonacci_ghost_cloud_lower:
        Current value of (lowest(high, length) + lowest(high, 5) + lowest(high, 8) +
        lowest(high, 13) + lowest(high, 21) + lowest(high, 34) + lowest(high, 55) +
        lowest(high, 89) + lowest(high, 144) + lowest(high, 233) + lowest(high,
        377)) / 11.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fibonacci_ghost_cloud_upper', 'fibonacci_ghost_cloud_lower']] = bta.fibonacci_ghost_cloud(df['high'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.fibonacci_ghost_cloud(length=3, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("fibonacci_ghost_cloud", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(fibonacci_ghost_cloud)


if __name__ == "__main__":
    test()
