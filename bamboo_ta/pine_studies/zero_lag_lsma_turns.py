"""Zero lag lsma turns on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import first
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag, linear
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def zero_lag_lsma_turns(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Subtract a double regression endpoint from twice the first and mark changes in slope direction."""
    positive(length=length)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = linear(close, length)
    line = 2 * basis - linear(basis, length)
    rise = first(line > lag(line))
    fall = first(line < lag(line))
    table = pd.DataFrame(
        {
            "zero_lag_lsma_turns_line": line,
            "zero_lag_lsma_turns_rise": rise.astype(int),
            "zero_lag_lsma_turns_fall": fall.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


zero_lag_lsma_turns.__doc__ = """
Name:
    Zero Lag Lsma Turns

Description:
    Subtract a double regression endpoint from twice the first and mark changes in slope
    direction.

Sources:
    Zero Lag LSMA 3-Color by Naoto1981, Pine v6, revision 173171 (MPL-2.0).
    https://www.tradingview.com/script/4tmYbfwa/

Formula:
    basis = linear(close, length)
    line = 2 * basis - linear(basis, length)
    rise = first(line > lag(line))
    fall = first(line < lag(line))

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=38.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Subtract a double regression endpoint from twice the first and mark changes in slope
    direction.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns zero_lag_lsma_turns_line, zero_lag_lsma_turns_rise, zero_lag_lsma_turns_fall.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    zero_lag_lsma_turns_line:
        Current value of 2 * basis - linear(basis, length).
    zero_lag_lsma_turns_rise:
        1 when true, otherwise 0. first(line > lag(line)).
    zero_lag_lsma_turns_fall:
        1 when true, otherwise 0. first(line < lag(line)).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['zero_lag_lsma_turns_line', 'zero_lag_lsma_turns_rise', 'zero_lag_lsma_turns_fall']] = bta.zero_lag_lsma_turns(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.zero_lag_lsma_turns(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("zero_lag_lsma_turns", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(zero_lag_lsma_turns)


if __name__ == "__main__":
    test()
