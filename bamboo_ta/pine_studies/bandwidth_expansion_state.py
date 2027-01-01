"""Bandwidth expansion state on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.pine_studies._windows import full_high, full_low, lag, rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def bandwidth_expansion_state(
    close: pd.Series,
    length: int = 20,
    window: int = 125,
    multiplier: float = 2.0,
    threshold: float = 0.02,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Measure Bollinger width as a percent of price and track its extrema and signed changes against a threshold."""
    positive(length=length)
    positive(window=window)
    bounded(multiplier, 0)
    bounded(threshold, 0)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    width = 200 * multiplier * ratio(deviation(close, length), mean(close, length))
    delta = rounded(width - lag(width), 9)
    peak = full_high(width, window)
    floor = full_low(width, window)
    expansion = delta >= threshold
    contraction = delta < 0
    table = pd.DataFrame(
        {
            "bandwidth_expansion_state_width": width,
            "bandwidth_expansion_state_delta": delta,
            "bandwidth_expansion_state_peak": peak,
            "bandwidth_expansion_state_floor": floor,
            "bandwidth_expansion_state_expansion": expansion.astype(int),
            "bandwidth_expansion_state_contraction": contraction.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


bandwidth_expansion_state.__doc__ = """
Name:
    Bandwidth Expansion State

Description:
    Measure Bollinger width as a percent of price and track its extrema and signed
    changes against a threshold.

Sources:
    Bollinger BandWidth Colored by Naji_EL_HAJJ_HASSAN, Pine v6, revision 176579 (MPL-2.0).
    https://www.tradingview.com/script/7vdLbCJa/

Formula:
    width = 200 * multiplier * ratio(deviation(close, length), mean(close, length))
    delta = rounded(width - lag(width), 9)
    peak = full_high(width, window)
    floor = full_low(width, window)
    expansion = delta >= threshold
    contraction = delta < 0

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    width=19, delta=20, peak=143, floor=143.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Measure Bollinger width as a percent of price and track its extrema and signed
    changes against a threshold.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 20.
    - window (int): Window in bars. Positive integer. Default is 125.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - threshold (float): Nonnegative threshold. Default is 0.02.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bandwidth_expansion_state_width, bandwidth_expansion_state_delta, bandwidth_expansion_state_peak, bandwidth_expansion_state_floor, bandwidth_expansion_state_expansion, bandwidth_expansion_state_contraction.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    bandwidth_expansion_state_width:
        Current value of 200 * multiplier * ratio(deviation(close, length),
        mean(close, length)).
    bandwidth_expansion_state_delta:
        Current value of rounded(width - lag(width), 9).
    bandwidth_expansion_state_peak:
        Current value of full_high(width, window).
    bandwidth_expansion_state_floor:
        Current value of full_low(width, window).
    bandwidth_expansion_state_expansion:
        1 when true, otherwise 0. delta >= threshold.
    bandwidth_expansion_state_contraction:
        1 when true, otherwise 0. delta < 0.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['bandwidth_expansion_state_width', 'bandwidth_expansion_state_delta', 'bandwidth_expansion_state_peak', 'bandwidth_expansion_state_floor', 'bandwidth_expansion_state_expansion', 'bandwidth_expansion_state_contraction']] = bta.bandwidth_expansion_state(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.bandwidth_expansion_state(length=21, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("bandwidth_expansion_state", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(bandwidth_expansion_state)


if __name__ == "__main__":
    test()
