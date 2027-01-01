"""Historical close extremes on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def historical_close_extremes(
    close: pd.Series,
    length: int = 50,
    lag_bars: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Look back a fixed number of bars to the high and low of an earlier closing window. Assumes nonzero closes."""
    positive(length=length)
    positive(lag_bars=lag_bars)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    upper = lag(highest(close, length), lag_bars)
    lower = lag(lowest(close, length), lag_bars)
    table = pd.DataFrame(
        {"historical_close_extremes_upper": upper, "historical_close_extremes_lower": lower},
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


historical_close_extremes.__doc__ = """
Name:
    Historical Close Extremes

Description:
    Look back a fixed number of bars to the high and low of an earlier closing window.
    Assumes nonzero closes.

Sources:
    High/Low X Bars Ago by Pine-Labs, Pine v4, revision 218197 (MPL-2.0).
    https://www.tradingview.com/script/i10d1dOO/

Formula:
    upper = lag(highest(close, length), lag_bars)
    lower = lag(lowest(close, length), lag_bars)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    upper=50, lower=50.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Look back a fixed number of bars to the high and low of an earlier closing window.
    Assumes nonzero closes.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 50.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 50.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns historical_close_extremes_upper, historical_close_extremes_lower.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    historical_close_extremes_upper:
        Current value of lag(highest(close, length), lag_bars).
    historical_close_extremes_lower:
        Current value of lag(lowest(close, length), lag_bars).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['historical_close_extremes_upper', 'historical_close_extremes_lower']] = bta.historical_close_extremes(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.historical_close_extremes(length=51, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("historical_close_extremes", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(historical_close_extremes)


if __name__ == "__main__":
    test()
