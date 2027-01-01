"""Closed-candle Flow Weighted Volume Oscillator calculation."""

import pandas as pd

from bamboo_ta._chart_windows import choose, full_high, full_low
from bamboo_ta._pine_stats import ema, ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def flow_weighted_volume_oscillator(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 20,
    smoothing: int = 50,
    signal: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth body-directed range-scaled volume and center it on rolling flow extremes before final smoothing."""
    positive(length=length, smoothing=smoothing, signal=signal)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    floor = full_low(volume, length)
    scaled = 100 * ratio(volume - floor, full_high(volume, length) - floor + 1e-10)
    flow = ema(choose(close > open_, scaled, -scaled), smoothing)
    mid = (full_high(flow, length) + full_low(flow, length)) / 2
    value = ema(flow - mid, signal)
    result = pd.DataFrame({"fwvo_flow": flow, "fwvo_value": value}, index=open_.index)
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


flow_weighted_volume_oscillator.__doc__ = """
Name:
    Flow Weighted Volume Oscillator

Description:
    Smooth body-directed range-scaled volume and center it on rolling flow extremes before
    final smoothing.

Sources:
    Flow-Weighted Volume Oscillator (FWVO) by quanvntaoiyeuquehuongvn, Pine v6, revision 203703 (MPL-2.0).
    https://www.tradingview.com/script/VNa97CL2/

Formula:
    floor = full_low(volume, length)
    scaled = 100 * ratio(volume - floor, full_high(volume, length) - floor + 1e-10)
    flow = ema(choose(close > open_, scaled, -scaled), smoothing)
    mid = (full_high(flow, length) + full_low(flow, length)) / 2
    value = ema(flow - mid, signal)

Availability:
    EMA seeds use the first complete window. Closed candles only. Leading missing bars on the deterministic baseline: fwvo_flow=68, fwvo_value=116.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Smooth body-directed range-scaled volume and center it on rolling flow extremes before
    final smoothing. Read the current row before applying any shift or fill.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 20.
    - smoothing (int): Smoothing in bars. Default is 50.
    - signal (int): Signal in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fwvo_flow, fwvo_value.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fwvo_flow:
        Value of flow on the current candle.
    fwvo_value:
        Value of value on the current candle.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['fwvo_flow', 'fwvo_value']] = bta.flow_weighted_volume_oscillator(df['open'], df['close'], df['volume'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.flow_weighted_volume_oscillator(length=22, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("flow_weighted_volume_oscillator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(flow_weighted_volume_oscillator)


if __name__ == "__main__":
    test()
