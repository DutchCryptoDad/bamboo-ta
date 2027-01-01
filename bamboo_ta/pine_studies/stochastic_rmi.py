"""Stochastic rmi on closed candles."""

import pandas as pd
from numpy import maximum

from bamboo_ta._chart_windows import choose
from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_windows import positive
from bamboo_ta._wilder import seeded_rma
from bamboo_ta.pine_studies._windows import lag, oscillator_range
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def stochastic_rmi(
    close: pd.Series,
    length: int = 14,
    lag_bars: int = 3,
    window: int = 14,
    smooth: int = 3,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Apply stochastic normalization to Wilder-smoothed multi-bar momentum strength, then smooth twice."""
    positive(length=length)
    positive(lag_bars=lag_bars)
    positive(window=window)
    positive(smooth=smooth)
    positive(signal=signal)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    move = close - lag(close, lag_bars)
    up = seeded_rma(maximum(move, 0), length)
    down = seeded_rma(maximum(-move, 0), length)
    strength = choose(down == 0, 100, 100 * ratio(up, up + down))
    quick = mean(oscillator_range(strength, window), smooth)
    slow = mean(quick, signal)
    table = pd.DataFrame(
        {
            "stochastic_rmi_strength": strength,
            "stochastic_rmi_quick": quick,
            "stochastic_rmi_slow": slow,
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


stochastic_rmi.__doc__ = """
Name:
    Stochastic Rmi

Description:
    Apply stochastic normalization to Wilder-smoothed multi-bar momentum strength, then
    smooth twice.

Sources:
    Stochastic RMI by barisergan, Pine v5, revision 199626 (MPL-2.0).
    https://www.tradingview.com/script/Rnwz07YQ/

Formula:
    move = close - lag(close, lag_bars)
    up = seeded_rma(maximum(move, 0), length)
    down = seeded_rma(maximum(-move, 0), length)
    strength = choose(down == 0, 100, 100 * ratio(up, up + down))
    quick = mean(oscillator_range(strength, window), smooth)
    slow = mean(quick, signal)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    strength=16, quick=19, slow=21.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Apply stochastic normalization to Wilder-smoothed multi-bar momentum strength, then
    smooth twice.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 3.
    - window (int): Window in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 3.
    - signal (int): Signal in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns stochastic_rmi_strength, stochastic_rmi_quick, stochastic_rmi_slow.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    stochastic_rmi_strength:
        Current value of choose(down == 0, 100, 100 * ratio(up, up + down)).
    stochastic_rmi_quick:
        Current value of mean(oscillator_range(strength, window), smooth).
    stochastic_rmi_slow:
        Current value of mean(quick, signal).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['stochastic_rmi_strength', 'stochastic_rmi_quick', 'stochastic_rmi_slow']] = bta.stochastic_rmi(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.stochastic_rmi(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("stochastic_rmi", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(stochastic_rmi)


if __name__ == "__main__":
    test()
