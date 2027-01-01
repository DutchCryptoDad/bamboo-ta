"""Closed-candle Jim Berg Volatility calculation."""

import pandas as pd

from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def jim_berg_volatility(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 10,
    window: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compute Jim Berg entry and exit levels, a rolling volatility stop and a high EMA target."""
    positive(length=length, window=window)
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    width = 2 * chart_atr(high, low, close, length)
    entry = lowest(low, window) + width
    exit_line = highest(high, window) - width
    stop = highest(close - width, 15)
    target = ema(high, 13) + width
    result = pd.DataFrame(
        {"jbv_entry": entry, "jbv_exit_line": exit_line, "jbv_stop": stop, "jbv_target": target},
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


jim_berg_volatility.__doc__ = """
Name:
    Jim Berg Volatility

Description:
    Compute Jim Berg entry and exit levels, a rolling volatility stop and a high EMA target.

Sources:
    ATR Volatility Based System Jim Berg by ceyhun, Pine v4, revision 203201 (MPL-2.0).
    https://www.tradingview.com/script/UxWO2H5P/

Formula:
    width = 2 * chart_atr(high, low, close, length)
    entry = lowest(low, window) + width
    exit_line = highest(high, window) - width
    stop = highest(close - width, 15)
    target = ema(high, 13) + width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: jbv_entry=9, jbv_exit_line=9, jbv_stop=9, jbv_target=9.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compute Jim Berg entry and exit levels, a rolling volatility stop and a high EMA target.
    Read the current row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 10.
    - window (int): Window in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns jbv_entry, jbv_exit_line, jbv_stop, jbv_target.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    jbv_entry:
        Value of entry on the current candle.
    jbv_exit_line:
        Value of exit line on the current candle.
    jbv_stop:
        Value of stop on the current candle.
    jbv_target:
        Value of target on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['jbv_entry', 'jbv_exit_line', 'jbv_stop', 'jbv_target']] = bta.jim_berg_volatility(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.jim_berg_volatility(length=12, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("jim_berg_volatility", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(jim_berg_volatility)


if __name__ == "__main__":
    test()
