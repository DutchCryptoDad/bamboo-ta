"""Closed-candle Median Deviation Channel calculation."""

import pandas as pd

from bamboo_ta._chart_windows import absolute_dev, middle
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def median_deviation_channel(
    close: pd.Series,
    length: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Center a channel on the nearest-rank median. Use the mean absolute deviation about the sample mean for width."""
    positive(length=length)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    center = middle(close, length)
    width = absolute_dev(close, length)
    upper = center + width
    lower = center - width
    result = pd.DataFrame(
        {"mdc_center": center, "mdc_upper": upper, "mdc_lower": lower}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


median_deviation_channel.__doc__ = """
Name:
    Median Deviation Channel

Description:
    Center a channel on the nearest-rank median. Use the mean absolute deviation about the
    sample mean for width.

Sources:
    Median Deviation Bands | 𝙌𝙪𝙖𝙣𝙩𝙪𝙢𝙍𝙚𝙨𝙚𝙖𝙧𝙘𝙝 by QuantumResearch, Pine v6, revision 208878 (MPL-2.0).
    https://www.tradingview.com/script/ZsUmDs8T/

Formula:
    center = middle(close, length)
    width = absolute_dev(close, length)
    upper = center + width
    lower = center - width

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: mdc_center=49, mdc_upper=49, mdc_lower=49.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Center a channel on the nearest-rank median. Read the current row before applying any
    shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns mdc_center, mdc_upper, mdc_lower.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    mdc_center:
        Value of center on the current candle.
    mdc_upper:
        Value of upper on the current candle.
    mdc_lower:
        Value of lower on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['mdc_center', 'mdc_upper', 'mdc_lower']] = bta.median_deviation_channel(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.median_deviation_channel(length=52, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("median_deviation_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(median_deviation_channel)


if __name__ == "__main__":
    test()
