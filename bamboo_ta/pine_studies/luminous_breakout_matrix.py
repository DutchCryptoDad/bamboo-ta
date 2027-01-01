"""Luminous breakout matrix on closed candles."""

import pandas as pd

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import deviation, ratio
from bamboo_ta._pine_stats import ema as seeded_ema
from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def luminous_breakout_matrix(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 14,
    multiplier: float = 2.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth close-location volume imbalance and compare activity with a population-deviation threshold."""
    positive(length=length)
    bounded(multiplier, 0)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    delta = choose(high == low, 0, volume * ratio(close - low - (high - close), high - low))
    flow = seeded_ema(delta, length)
    threshold = mean(volume, 20) + multiplier * deviation(volume, 20)
    surge = volume > threshold
    table = pd.DataFrame(
        {
            "luminous_breakout_matrix_delta": delta,
            "luminous_breakout_matrix_flow": flow,
            "luminous_breakout_matrix_threshold": threshold,
            "luminous_breakout_matrix_surge": surge.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


luminous_breakout_matrix.__doc__ = """
Name:
    Luminous Breakout Matrix

Description:
    Smooth close-location volume imbalance and compare activity with a population-
    deviation threshold.

Sources:
    Luminous Volume Flow & Breakout Matrix [Pineify] by Pineify, Pine v6, revision 177163 (MPL-2.0).
    https://www.tradingview.com/script/8QTS89ip/

Formula:
    delta = choose(high == low, 0, volume * ratio(close - low - (high - close), high -
    low))
    flow = seeded_ema(delta, length)
    threshold = mean(volume, 20) + multiplier * deviation(volume, 20)
    surge = volume > threshold

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    delta=0, flow=13, threshold=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Smooth close-location volume imbalance and compare activity with a population-
    deviation threshold.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - multiplier (float): Nonnegative width or threshold multiplier. Default is 2.0.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns luminous_breakout_matrix_delta, luminous_breakout_matrix_flow, luminous_breakout_matrix_threshold, luminous_breakout_matrix_surge.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    luminous_breakout_matrix_delta:
        Current value of choose(high == low, 0, volume * ratio(close - low - (high -
        close), high - low)).
    luminous_breakout_matrix_flow:
        Current value of seeded_ema(delta, length).
    luminous_breakout_matrix_threshold:
        Current value of mean(volume, 20) + multiplier * deviation(volume, 20).
    luminous_breakout_matrix_surge:
        1 when true, otherwise 0. volume > threshold.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['luminous_breakout_matrix_delta', 'luminous_breakout_matrix_flow', 'luminous_breakout_matrix_threshold', 'luminous_breakout_matrix_surge']] = bta.luminous_breakout_matrix(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.luminous_breakout_matrix(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("luminous_breakout_matrix", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(luminous_breakout_matrix)


if __name__ == "__main__":
    test()
