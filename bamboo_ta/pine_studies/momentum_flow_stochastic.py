"""Momentum flow stochastic on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import full_stoch, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def momentum_flow_stochastic(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 5,
    smooth: int = 2,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Smooth stochastic location twice and track the slope of the slower line around the 45 to 55 neutral zone."""
    positive(length=length)
    positive(smooth=smooth)
    positive(signal=signal)
    if any(
        verify_series(s, 1) is None
        for s in (
            high,
            low,
            close,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    fast = mean(full_stoch(close, high, low, length), smooth)
    slow = mean(fast, signal)
    rising = slow >= lag(slow)
    neutral = (slow >= 45) & (slow <= 55)
    table = pd.DataFrame(
        {
            "momentum_flow_stochastic_fast": fast,
            "momentum_flow_stochastic_slow": slow,
            "momentum_flow_stochastic_rising": rising.astype(int),
            "momentum_flow_stochastic_neutral": neutral.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


momentum_flow_stochastic.__doc__ = """
Name:
    Momentum Flow Stochastic

Description:
    Smooth stochastic location twice and track the slope of the slower line around the
    45 to 55 neutral zone.

Sources:
    Momentum Flow Stochastic by NavyVeteran, Pine v6, revision 234841 (MPL-2.0).
    https://www.tradingview.com/script/wbYfoant/

Formula:
    fast = mean(full_stoch(close, high, low, length), smooth)
    slow = mean(fast, signal)
    rising = slow >= lag(slow)
    neutral = (slow >= 45) & (slow <= 55)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    fast=5, slow=7.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Smooth stochastic location twice and track the slope of the slower line around the
    45 to 55 neutral zone.
    EMA uses a full simple seed. Extrema need complete windows.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 5.
    - smooth (int): Smooth in bars. Positive integer. Default is 2.
    - signal (int): Signal in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns momentum_flow_stochastic_fast, momentum_flow_stochastic_slow, momentum_flow_stochastic_rising, momentum_flow_stochastic_neutral.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    momentum_flow_stochastic_fast:
        Current value of mean(full_stoch(close, high, low, length), smooth).
    momentum_flow_stochastic_slow:
        Current value of mean(fast, signal).
    momentum_flow_stochastic_rising:
        1 when true, otherwise 0. slow >= lag(slow).
    momentum_flow_stochastic_neutral:
        1 when true, otherwise 0. (slow >= 45) & (slow <= 55).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['momentum_flow_stochastic_fast', 'momentum_flow_stochastic_slow', 'momentum_flow_stochastic_rising', 'momentum_flow_stochastic_neutral']] = bta.momentum_flow_stochastic(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.momentum_flow_stochastic(length=6, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("momentum_flow_stochastic", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(momentum_flow_stochastic)


if __name__ == "__main__":
    test()
