"""Closed-candle Equal High Low calculations."""

import pandas as pd

from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta._trailing import ema
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def equal_high_low(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 500,
    threshold: float = 5.0,
    tolerance: float = 0.05,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Report approximate level formation with the default RSI filter."""
    positive(length=length)
    bounded(threshold, 0)
    bounded(tolerance, 0)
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
    bounded(threshold, 0, 50)
    tol = ema((high.diff().abs() + low.diff().abs()) / 2, length) * tolerance
    a = high.diff().abs() < tol
    b = low.diff().abs() < tol
    x = rsi(close, 14)
    values = (
        tol,
        a & ~a.shift(fill_value=False) & (x > 50 + threshold),
        b & ~b.shift(fill_value=False) & (x < 50 - threshold),
    )
    result = pd.DataFrame(
        dict(zip(["eql_distance", "eql_high", "eql_low"], values, strict=True)), index=high.index
    )
    for label in ["eql_high", "eql_low"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


equal_high_low.__doc__ = """
Name:
    Equal High Low

Description:
    Report approximate level formation with the default RSI filter.

Sources:
    Equal High/Low (EQH/EQL) [AlgoAlpha] by AlgoAlpha, Pine v6, revision 198728 (MPL-2.0).
    https://www.tradingview.com/script/R53Wm3YL-Equal-High-Low-EQH-EQL-AlgoAlpha/

Formula:
    Smooth the mean absolute high and low changes. Multiply by tolerance and compare adjacent
    extremes strictly. Require a new match and Wilder RSI 14 outside 50 plus or minus
    threshold. Outputs cover formation, not the subsequent drawing lifecycle.

Availability:
    Read the result after the candle closes. Windows use the current and earlier rows.
    Keep missing warm-up values. Exponential filters start at the first observation
    unless the formula specifies a Wilder seed.

Interpretation:
    Distance allowed from the second bar. Compare consecutive valid observations.

Parameters:
    - high (pd.Series): Aligned candle high values.
    - low (pd.Series): Aligned candle low values.
    - close (pd.Series): Aligned candle close values.
    - length (int): Main lookback in bars. Default is 500.
    - threshold (float): Non-negative signal boundary. Default is 5.0.
    - tolerance (float): Tolerance period. Default is 0.05.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns eql_distance, eql_high, eql_low. Empty input returns None. A prefix
    adds prefix_ before each column.

Column meaning + practical usage:
    eql_distance:
        Distance allowed from the second bar.
    eql_high:
        New filtered high pair.
    eql_low:
        New filtered low pair.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['eql_distance', 'eql_high', 'eql_low']] = bta.equal_high_low(df['high'], df['low'], df['close'])

    # Method 2: Inspect one output
    result = bta.equal_high_low(df['high'], df['low'], df['close'])
    feature = result['eql_distance']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.equal_high_low(length=502, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("equal_high_low", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Compare raw values before applying offsets or filling missing rows.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(equal_high_low)


if __name__ == "__main__":
    test()
