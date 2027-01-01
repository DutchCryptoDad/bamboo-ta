"""Tema wma retest on closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def tema_wma_retest(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 26,
    window: int = 26,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare triple exponential and weighted trends. Flag candles straddling the WMA and aligned with the trend sign."""
    positive(length=length)
    positive(window=window)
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
    single = ema(close, length)
    double = ema(single, length)
    tema = 3 * (single - double) + ema(double, length)
    line = weighted(close, window)
    touch = (low <= line) & (high >= line)
    buy = (tema > line) & touch
    sell = (tema < line) & touch
    table = pd.DataFrame(
        {
            "tema_wma_retest_tema": tema,
            "tema_wma_retest_line": line,
            "tema_wma_retest_buy": buy.astype(int),
            "tema_wma_retest_sell": sell.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


tema_wma_retest.__doc__ = """
Name:
    Tema Wma Retest

Description:
    Compare triple exponential and weighted trends. Flag candles straddling the WMA and
    aligned with the trend sign.

Sources:
    TEMA vs WMA — Retest & Crossover Alerts (with visible label) by Brian_Heady, Pine v5, revision 204783 (MPL-2.0).
    https://www.tradingview.com/script/WNPUhg8S/

Formula:
    single = ema(close, length)
    double = ema(single, length)
    tema = 3 * (single - double) + ema(double, length)
    line = weighted(close, window)
    touch = (low <= line) & (high >= line)
    buy = (tema > line) & touch
    sell = (tema < line) & touch

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    tema=0, line=25.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare triple exponential and weighted trends. Flag candles straddling the WMA and
    aligned with the trend sign.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 26.
    - window (int): Window in bars. Positive integer. Default is 26.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns tema_wma_retest_tema, tema_wma_retest_line, tema_wma_retest_buy, tema_wma_retest_sell.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    tema_wma_retest_tema:
        Current value of 3 * (single - double) + ema(double, length).
    tema_wma_retest_line:
        Current value of weighted(close, window).
    tema_wma_retest_buy:
        1 when true, otherwise 0. (tema > line) & touch.
    tema_wma_retest_sell:
        1 when true, otherwise 0. (tema < line) & touch.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['tema_wma_retest_tema', 'tema_wma_retest_line', 'tema_wma_retest_buy', 'tema_wma_retest_sell']] = bta.tema_wma_retest(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.tema_wma_retest(length=27, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("tema_wma_retest", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(tema_wma_retest)


if __name__ == "__main__":
    test()
