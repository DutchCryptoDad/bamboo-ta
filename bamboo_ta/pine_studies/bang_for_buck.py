"""Bang for buck on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import true_span
from bamboo_ta._pine_series import highest, lowest, mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bang_for_buck(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 200,
    window: int = 252,
    capital: float = 10000.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Express mean true range per hundred units of invested capital, then compare with trailing extrema."""
    positive(length=length)
    positive(window=window)
    bounded(capital, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    value = ratio(capital * mean(true_span(high, low, close), length), close) / 100
    upper = highest(value, window)
    lower = lowest(value, window)
    table = pd.DataFrame(
        {"bang_for_buck_value": value, "bang_for_buck_upper": upper, "bang_for_buck_lower": lower},
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


bang_for_buck.__doc__ = """
Name:
    Bang For Buck

Description:
    Express mean true range per hundred units of invested capital, then compare with
    trailing extrema.

Sources:
    Bang For The Buck by ceyhun, Pine v4, revision 230952 (MPL-2.0).
    https://www.tradingview.com/script/t9T0Y6Gh/

Formula:
    value = ratio(capital * mean(true_span(high, low, close), length), close) / 100
    upper = highest(value, window)
    lower = lowest(value, window)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    value=199, upper=199, lower=199.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Express mean true range per hundred units of invested capital, then compare with
    trailing extrema.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 200.
    - window (int): Window in bars. Positive integer. Default is 252.
    - capital (float): Nonnegative currency budget. Default is 10000.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bang_for_buck_value, bang_for_buck_upper, bang_for_buck_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    bang_for_buck_value:
        Current value of ratio(capital * mean(true_span(high, low, close), length),
        close) / 100.
    bang_for_buck_upper:
        Current value of highest(value, window).
    bang_for_buck_lower:
        Current value of lowest(value, window).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bang_for_buck_value', 'bang_for_buck_upper', 'bang_for_buck_lower']] = bta.bang_for_buck(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.bang_for_buck(length=201, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bang_for_buck", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bang_for_buck)


if __name__ == "__main__":
    test()
