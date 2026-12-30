"""Squid channel on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, weighted
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def squid_channel(
    close: pd.Series,
    fast: int = 8,
    slow: int = 13,
    multiplier: float = 2.618,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Cascade six Fibonacci-length weighted averages and wrap the fifth stage in a population-deviation envelope."""
    positive(fast=fast)
    positive(slow=slow)
    bounded(multiplier, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    third = fast + slow
    fourth = slow + third
    fifth = third + fourth
    sixth = fourth + fifth
    stage = weighted(
        weighted(weighted(weighted(weighted(close, fast), slow), third), fourth), fifth
    )
    line = weighted(stage, sixth)
    basis = mean(stage, sixth)
    width = multiplier * deviation(stage, sixth)
    upper = basis + width
    lower = basis - width
    expansion = first((upper > lag(upper)) & (lower < lag(lower)))
    table = pd.DataFrame(
        {
            "squid_channel_line": line,
            "squid_channel_upper": upper,
            "squid_channel_lower": lower,
            "squid_channel_expansion": expansion.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


squid_channel.__doc__ = """
Name:
    Squid Channel

Description:
    Cascade six Fibonacci-length weighted averages and wrap the fifth stage in a
    population-deviation envelope.

Sources:
    Squid Channel by khlin712, Pine v5, revision 177365 (MPL-2.0).
    https://www.tradingview.com/script/8baQfhYD/

Formula:
    third = fast + slow
    fourth = slow + third
    fifth = third + fourth
    sixth = fourth + fifth
    stage = weighted(weighted(weighted(weighted(weighted(close, fast), slow), third),
    fourth), fifth)
    line = weighted(stage, sixth)
    basis = mean(stage, sixth)
    width = multiplier * deviation(stage, sixth)
    upper = basis + width
    lower = basis - width
    expansion = first((upper > lag(upper)) & (lower < lag(lower)))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=214, upper=214, lower=214.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Cascade six Fibonacci-length weighted averages and wrap the fifth stage in a
    population-deviation envelope.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - fast (int): Fast in bars. Positive integer. Default is 8.
    - slow (int): Slow in bars. Positive integer. Default is 13.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.618.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns squid_channel_line, squid_channel_upper, squid_channel_lower, squid_channel_expansion.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    squid_channel_line:
        Current value of weighted(stage, sixth).
    squid_channel_upper:
        Current value of basis + width.
    squid_channel_lower:
        Current value of basis - width.
    squid_channel_expansion:
        1 when true, otherwise 0. first((upper > lag(upper)) & (lower <
        lag(lower))).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['squid_channel_line', 'squid_channel_upper', 'squid_channel_lower', 'squid_channel_expansion']] = bta.squid_channel(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.squid_channel(fast=9, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("squid_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(squid_channel)


if __name__ == "__main__":
    test()
