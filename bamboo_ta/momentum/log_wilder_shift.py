"""Closed-candle Log Wilder Shift calculation."""

import pandas as pd

from bamboo_ta._pine_stats import positive_log
from bamboo_ta._pine_windows import positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def log_wilder_shift(
    close: pd.Series,
    length: int = 14,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare the natural logarithm of Wilder price one and four bars back."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    smooth = positive_log(seeded_rma(close, length))
    value = smooth.shift() - smooth.shift(4)
    result = pd.DataFrame({"lws_value": value}, index=close.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


log_wilder_shift.__doc__ = """
Name:
    Log Wilder Shift

Description:
    Compare the natural logarithm of Wilder price one and four bars back.

Sources:
    Log XZ by RafaelZioni, Pine v4, revision 223782 (MPL-2.0).
    https://www.tradingview.com/script/muQdxZZ8/

Formula:
    smooth = positive_log(seeded_rma(close, length))
    value = smooth.shift() - smooth.shift(4)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: lws_value=17.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Compare the natural logarithm of Wilder price one and four bars back. Read the current row
    before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns lws_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    lws_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['lws_value']] = bta.log_wilder_shift(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.log_wilder_shift(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("log_wilder_shift", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(log_wilder_shift)


if __name__ == "__main__":
    test()
