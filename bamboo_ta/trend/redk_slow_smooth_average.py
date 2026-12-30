"""RedK Slow Smooth Average for closed candles."""

import pandas as pd

from bamboo_ta._pine_stats import weighted
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def redk_slow_smooth_average(
    close: pd.Series,
    length: int = 15,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Spread one smoothing budget over three weighted averages."""
    positive(length=length)
    if any(verify_series(series, 1) is None for series in (close,)):
        return None
    close = close.astype(float)
    # Round one third to the nearest integer and divide the remaining periods between the first and last WMA.
    line = close
    if length > 2:
        middle = round(length / 3)
        last = (length - middle) // 2
        line = weighted(weighted(weighted(close, length - middle - last), middle), last)
    rising = line.diff() > 0
    previous = rising.shift(fill_value=False)
    values = line, rising & ~previous, ~rising & previous
    result = pd.DataFrame(
        dict(zip(["rss_line", "rss_up", "rss_down"], values, strict=True)), index=close.index
    )
    for label in ["rss_up", "rss_down"]:
        result[label] = result[label].astype(int)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


redk_slow_smooth_average.__doc__ = """
Name:
    RedK Slow Smooth Average

Description:
    Spread one smoothing budget over three weighted averages.

Sources:
    RedK Slow_Smooth Average (RSS_WMA) by RedKTrader, Pine v4, revision 173064 (MPL-2.0).
    https://www.tradingview.com/script/4nmGHAnL-RedK-Slow-Smooth-Average-RSS-WMA/

Formula:
    Round one third to the nearest integer and divide the remaining periods between the first
    and last WMA. Lengths below three bypass smoothing. Otherwise the line starts at bar
    length minus two.

Availability:
    Use completed candles in chronological order. Missing ratios remain undefined.
    Read warm-up behavior in Formula.
    An initial zero flag does not imply readiness.

Interpretation:
    Triple weighted price. Read flags on the bar that confirms the condition.

Parameters:
    - close (pd.Series): Aligned candle close values.
    - length (int): Primary observation window or period. Default is 15.
    - offset (int): Shift after calculation. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns rss_line, rss_up, rss_down. Empty input returns None. A prefix adds
    prefix_ before each column.

Column meaning + practical usage:
    rss_line:
        Triple weighted price.
    rss_up:
        Slope becomes positive.
    rss_down:
        Slope stops rising.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['rss_line', 'rss_up', 'rss_down']] = bta.redk_slow_smooth_average(df['close'])

    # Method 2: Inspect one output
    result = bta.redk_slow_smooth_average(df['close'])
    feature = result['rss_line']

    # Method 3: Join an alternate setting with unique names
    alternate = df.bta.redk_slow_smooth_average(length=17, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 4: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("redk_slow_smooth_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Inspect event rows with result.loc[result['rss_down'] != 0].
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(redk_slow_smooth_average)


if __name__ == "__main__":
    test()
