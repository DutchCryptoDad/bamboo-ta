"""Closed-candle Donchian Percent calculation."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta._trailing import rescale
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def donchian_percent(
    close: pd.Series,
    length: int = 20,
    smoothing: int = 2,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Locate the close inside its rolling closing range and compare two simple averages."""
    positive(length=length, smoothing=smoothing)
    if any(verify_series(x, 1) is None for x in (close,)):
        return None
    close = close.astype(float)
    position = 100 * rescale(close, length)
    value = mean(position, smoothing)
    signal = mean(position, 13)
    result = pd.DataFrame(
        {"dcp_position": position, "dcp_value": value, "dcp_signal": signal}, index=close.index
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


donchian_percent.__doc__ = """
Name:
    Donchian Percent

Description:
    Locate the close inside its rolling closing range and compare two simple averages.

Sources:
    Donchian Channels % by grnghost, Pine v5, revision 193042 (MPL-2.0).
    https://www.tradingview.com/script/MEaD8hzy/

Formula:
    position = 100 * rescale(close, length)
    value = mean(position, smoothing)
    signal = mean(position, 13)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: dcp_position=1, dcp_value=2, dcp_signal=13.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Locate the close inside its rolling closing range and compare two simple averages. Read
    the current row before applying any shift or fill.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - smoothing (int): Smoothing in bars. Default is 2.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dcp_position, dcp_value, dcp_signal.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dcp_position:
        Value of position on the current candle.
    dcp_value:
        Value of value on the current candle.
    dcp_signal:
        Value of signal on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dcp_position', 'dcp_value', 'dcp_signal']] = bta.donchian_percent(df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.donchian_percent(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("donchian_percent", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(donchian_percent)


if __name__ == "__main__":
    test()
