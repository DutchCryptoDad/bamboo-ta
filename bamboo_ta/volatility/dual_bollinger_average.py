"""Closed-candle Dual Bollinger Average calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def dual_bollinger_average(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Track nested half and full population deviation bands in the default simple average mode."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    center = mean(close, length)
    width = deviation(close, length)
    inner_high = center + width / 2
    inner_low = center - width / 2
    outer_high = center + width
    outer_low = center - width
    result = pd.DataFrame(
        {
            "dba_center": center,
            "dba_inner_high": inner_high,
            "dba_inner_low": inner_low,
            "dba_outer_high": outer_high,
            "dba_outer_low": outer_low,
        },
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


dual_bollinger_average.__doc__ = """
Name:
    Dual Bollinger Average

Description:
    Track nested half and full population deviation bands in the default simple average mode.

Sources:
    DBMA - Dual Bollinger Moving Average by finallynitin, Pine v5, revision 1073 (MPL-2.0).
    https://www.tradingview.com/script/5Q0rRNo6/

Formula:
    center = mean(close, length)
    width = deviation(close, length)
    inner_high = center + width / 2
    inner_low = center - width / 2
    outer_high = center + width
    outer_low = center - width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dba_center=19, dba_inner_high=19, dba_inner_low=19, dba_outer_high=19, dba_outer_low=19.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Track nested half and full population deviation bands in the default simple average mode.
    Read the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dba_center, dba_inner_high, dba_inner_low, dba_outer_high, dba_outer_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dba_center:
        Value of center on the current candle.
    dba_inner_high:
        Value of inner high on the current candle.
    dba_inner_low:
        Value of inner low on the current candle.
    dba_outer_high:
        Value of outer high on the current candle.
    dba_outer_low:
        Value of outer low on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dba_center', 'dba_inner_high', 'dba_inner_low', 'dba_outer_high', 'dba_outer_low']] = bta.dual_bollinger_average(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.dual_bollinger_average(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("dual_bollinger_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(dual_bollinger_average)


if __name__ == "__main__":
    test()
