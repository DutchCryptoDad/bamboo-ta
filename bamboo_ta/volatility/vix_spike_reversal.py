"""Closed-candle Vix Spike Reversal calculation."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, highest, lowest
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def vix_spike_reversal(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    window: int = 150,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect returns below the average of peak upside and downside excursions."""
    positive(length=length, window=window)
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
    peak = highest(close, length)
    floor = lowest(close, length)
    drop = 100 * ratio(peak - low, peak)
    rise = 100 * ratio(high - floor, floor)
    threshold = (highest(drop, window) + highest(rise, window)) / 2
    bull = cross_down(drop - threshold)
    bear = cross_down(rise - threshold)
    result = pd.DataFrame(
        {
            "vsr_drop": drop,
            "vsr_rise": rise,
            "vsr_threshold": threshold,
            "vsr_bull": bull.astype(int),
            "vsr_bear": bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


vix_spike_reversal.__doc__ = """
Name:
    Vix Spike Reversal

Description:
    Detect returns below the average of peak upside and downside excursions.

Sources:
    Vix Spike by xxattaxx, Pine v4, revision 207306 (MPL-2.0).
    https://www.tradingview.com/script/YWTTKeMD/

Formula:
    peak = highest(close, length)
    floor = lowest(close, length)
    drop = 100 * ratio(peak - low, peak)
    rise = 100 * ratio(high - floor, floor)
    threshold = (highest(drop, window) + highest(rise, window)) / 2
    bull = cross_down(drop - threshold)
    bear = cross_down(rise - threshold)

Availability:
    Closed candles only. Leading missing bars on the deterministic baseline: vsr_drop=0, vsr_rise=0, vsr_threshold=0, vsr_bull=0, vsr_bear=0.
    Zero flags can precede usable observations. Unavailable ratios remain missing
    unless the formula defines a fallback.

Interpretation:
    Detect returns below the average of peak upside and downside excursions. Read the current
    row before applying any shift or fill.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 14.
    - window (int): Window in bars. Default is 150.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsr_drop, vsr_rise, vsr_threshold, vsr_bull, vsr_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vsr_drop:
        Value of drop on the current candle.
    vsr_rise:
        Value of rise on the current candle.
    vsr_threshold:
        Value of threshold on the current candle.
    vsr_bull:
        Event flag for bull (1 when true, otherwise 0).
    vsr_bear:
        Event flag for bear (1 when true, otherwise 0).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['vsr_drop', 'vsr_rise', 'vsr_threshold', 'vsr_bull', 'vsr_bear']] = bta.vix_spike_reversal(df['high'], df['low'], df['close'])

    # Method 2: Join an alternate setting with a prefix
    alternate = df.bta.vix_spike_reversal(length=16, prefix='alt', lookahead=False)
    joined = df.join(alternate)

    # Method 3: Retrieve the original table from a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vix_spike_reversal", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    The linked study identifies the calculation. Display objects and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(vix_spike_reversal)


if __name__ == "__main__":
    test()
