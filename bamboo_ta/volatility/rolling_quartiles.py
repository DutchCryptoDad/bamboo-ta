"""Closed-candle Rolling Quartiles calculation."""

import pandas as pd

from bamboo_ta._chart_windows import midpoint_quantile
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def rolling_quartiles(
    close: pd.Series,
    length: int = 20,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Interpolate at clamped sample midpoints for quartiles of trailing closes and report their interquartile spread."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    lower = midpoint_quantile(close, length, 0.25)
    median = midpoint_quantile(close, length, 0.5)
    upper = midpoint_quantile(close, length, 0.75)
    iqr = upper - lower
    result = pd.DataFrame(
        {"rqt_lower": lower, "rqt_median": median, "rqt_upper": upper, "rqt_iqr": iqr},
        index=close.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


rolling_quartiles.__doc__ = """
Name:
    Rolling Quartiles

Description:
    Interpolate at clamped sample midpoints for quartiles of trailing closes and report their interquartile spread.

Sources:
    Rolling Quartiles by DojiEmoji, Pine v5, revision 3410 (MPL-2.0).
    https://www.tradingview.com/script/0VZeLDp7/

Formula:
    lower = midpoint_quantile(close,length,0.25)
    median = midpoint_quantile(close,length,0.5)
    upper = midpoint_quantile(close,length,0.75)
    iqr = upper - lower

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: rqt_lower=19, rqt_median=19, rqt_upper=19, rqt_iqr=19.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Interpolate at clamped sample midpoints for quartiles of trailing closes and report their interquartile spread. Read the
    current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rqt_lower, rqt_median, rqt_upper, rqt_iqr.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    rqt_lower:
        Value of lower on the current candle.
    rqt_median:
        Value of median on the current candle.
    rqt_upper:
        Value of upper on the current candle.
    rqt_iqr:
        Value of iqr on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rqt_lower', 'rqt_median', 'rqt_upper', 'rqt_iqr']] = bta.rolling_quartiles(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.rolling_quartiles(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rolling_quartiles", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(rolling_quartiles)


if __name__ == "__main__":
    test()
