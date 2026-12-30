"""Doda stochastic on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def doda_stochastic(
    close: pd.Series,
    length: int = 8,
    window: int = 13,
    smooth: int = 9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Stochastically normalize smoothed closes before two more exponential smoothing stages. Flat ranges produce zero."""
    positive(length=length)
    positive(window=window)
    positive(smooth=smooth)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    basis = ema(close, length)
    floor = lowest(basis, window)
    span = highest(basis, window) - floor
    location = choose(span == 0, 0, 100 * ratio(basis - floor, span))
    line = ema(location, length)
    signal = ema(line, smooth)
    table = pd.DataFrame(
        {"doda_stochastic_line": line, "doda_stochastic_signal": signal}, index=close.index
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


doda_stochastic.__doc__ = """
Name:
    Doda Stochastic

Description:
    Stochastically normalize smoothed closes before two more exponential smoothing
    stages. Flat ranges produce zero.

Sources:
    Doda Stochastic by thermal_winds, Pine v5, revision 218918 (MPL-2.0).
    https://www.tradingview.com/script/iiszAM79/

Formula:
    basis = ema(close, length)
    floor = lowest(basis, window)
    span = highest(basis, window) - floor
    location = choose(span == 0, 0, 100 * ratio(basis - floor, span))
    line = ema(location, length)
    signal = ema(line, smooth)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    line=0, signal=0.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Stochastically normalize smoothed closes before two more exponential smoothing
    stages. Flat ranges produce zero.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 8.
    - window (int): Window in bars. Positive integer. Default is 13.
    - smooth (int): Smooth in bars. Positive integer. Default is 9.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns doda_stochastic_line, doda_stochastic_signal.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    doda_stochastic_line:
        Current value of ema(location, length).
    doda_stochastic_signal:
        Current value of ema(line, smooth).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['doda_stochastic_line', 'doda_stochastic_signal']] = bta.doda_stochastic(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.doda_stochastic(length=9, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("doda_stochastic", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(doda_stochastic)


if __name__ == "__main__":
    test()
