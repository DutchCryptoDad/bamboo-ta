"""Trap car extremes on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_stats import rsi
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import oscillator_range, rounded
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trap_car_extremes(
    close: pd.Series,
    length: int = 14,
    window: int = 14,
    smooth: int = 3,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Identify a smoothed stochastic RSI pinned at zero or one hundred. The slower line is a separate confirmation aid."""
    positive(length=length)
    positive(window=window)
    positive(smooth=smooth)
    positive(signal=signal)
    if any(verify_series(s, 1) is None for s in (close,)):
        return None
    close = close.astype(float)
    # Resolve trailing windows before shifting or filling the finished table.
    strength = rsi(close, length)
    quick = mean(oscillator_range(strength, window), smooth)
    slow = mean(quick, signal)
    floor = rounded(quick, 9) == 0
    ceiling = rounded(quick, 9) == 100
    table = pd.DataFrame(
        {
            "trap_car_extremes_quick": quick,
            "trap_car_extremes_slow": slow,
            "trap_car_extremes_floor": floor.astype(int),
            "trap_car_extremes_ceiling": ceiling.astype(int),
        },
        index=close.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


trap_car_extremes.__doc__ = """
Name:
    Trap Car Extremes

Description:
    Identify a smoothed stochastic RSI pinned at zero or one hundred. The slower line is
    a separate confirmation aid.

Sources:
    TrapCar by poppip, Pine v5, revision 247 (MPL-2.0).
    https://www.tradingview.com/script/sMStzTWK-TrapCar/

Formula:
    strength = rsi(close, length)
    quick = mean(oscillator_range(strength, window), smooth)
    slow = mean(quick, signal)
    floor = rounded(quick, 9) == 0
    ceiling = rounded(quick, 9) == 100

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=17, slow=19.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Identify a smoothed stochastic RSI pinned at zero or one hundred. The slower line is
    a separate confirmation aid.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - window (int): Window in bars. Positive integer. Default is 14.
    - smooth (int): Smooth in bars. Positive integer. Default is 3.
    - signal (int): Signal in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns trap_car_extremes_quick, trap_car_extremes_slow, trap_car_extremes_floor, trap_car_extremes_ceiling.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    trap_car_extremes_quick:
        Current value of mean(oscillator_range(strength, window), smooth).
    trap_car_extremes_slow:
        Current value of mean(quick, signal).
    trap_car_extremes_floor:
        1 when true, otherwise 0. rounded(quick, 9) == 0.
    trap_car_extremes_ceiling:
        1 when true, otherwise 0. rounded(quick, 9) == 100.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['trap_car_extremes_quick', 'trap_car_extremes_slow', 'trap_car_extremes_floor', 'trap_car_extremes_ceiling']] = bta.trap_car_extremes(df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.trap_car_extremes(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trap_car_extremes", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trap_car_extremes)


if __name__ == "__main__":
    test()
