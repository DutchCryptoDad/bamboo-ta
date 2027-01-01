"""Marsi on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def marsi(
    close: pd.Series,
    length: int = 14,
    fast: int = 2,
    slow: int = 13,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compute two simple means of Wilder RSI and show the portions extending above 70 or below 30."""
    positive(length=length)
    positive(fast=fast)
    positive(slow=slow)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = rsi(close, length)
    quick = mean(strength, fast)
    signal = mean(strength, slow)
    above = choose(quick >= 70, quick, 70)
    below = choose(quick <= 30, quick, 30)
    table = pd.DataFrame(
        {"marsi_quick": quick, "marsi_signal": signal, "marsi_above": above, "marsi_below": below},
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


marsi.__doc__ = """
Name:
    Marsi

Description:
    Compute two simple means of Wilder RSI and show the portions extending above 70 or
    below 30.

Sources:
    MARSI by RicardoSantos, Pine v5, revision 209214 (MPL-2.0).
    https://www.tradingview.com/script/aAAJgPEd/

Formula:
    strength = rsi(close, length)
    quick = mean(strength, fast)
    signal = mean(strength, slow)
    above = choose(quick >= 70, quick, 70)
    below = choose(quick <= 30, quick, 30)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=15, signal=26, above=0, below=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compute two simple means of Wilder RSI and show the portions extending above 70 or
    below 30.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - fast (int): Fast in bars. Positive integer. Default is 2.
    - slow (int): Slow in bars. Positive integer. Default is 13.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns marsi_quick, marsi_signal, marsi_above, marsi_below.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    marsi_quick:
        Current value of mean(strength, fast).
    marsi_signal:
        Current value of mean(strength, slow).
    marsi_above:
        Current value of choose(quick >= 70, quick, 70).
    marsi_below:
        Current value of choose(quick <= 30, quick, 30).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['marsi_quick', 'marsi_signal', 'marsi_above', 'marsi_below']] = bta.marsi(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.marsi(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("marsi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(marsi)


if __name__ == "__main__":
    test()
