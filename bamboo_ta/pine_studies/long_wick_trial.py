"""Long wick trial on closed candles."""

import pandas as pd

from bamboo_ta._pine_windows import chart_atr, positive
from bamboo_ta.pine_studies._windows import ema, lag
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def long_wick_trial(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 14,
    slow: int = 51,
    lag_bars: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare smoothed range against ATR. Separate strong EMA acceleration from atypical wick spreads and quiet bars."""
    positive(length=length)
    positive(slow=slow)
    positive(lag_bars=lag_bars)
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
    quick = ema(high - low, length) - chart_atr(high, low, close, length)
    long_term = ema(high - low, slow) - chart_atr(high, low, close, slow)
    quick_signal = (quick + lag(quick, lag_bars)) / 2
    slow_signal = (long_term + lag(long_term, lag_bars)) / 2
    unit = chart_atr(high, low, close, length)
    basis = ema(close, 21)
    residual = basis - ema(basis, 55)
    acceleration = ema(
        residual - (lag(residual, 5) + lag(residual, 4) + lag(residual, 3) + lag(residual, 2)) / 4,
        3,
    )
    spread = (quick + quick_signal) / 2
    strong = abs(acceleration) > 0.08 * unit
    unusual = (abs(acceleration) < 0.08 * unit) & (abs(spread) > 0.025 * unit) | (
        spread > 0.075 * unit
    )
    down = spread < -0.05 * unit
    quiet = (abs(spread) < 0.025 * unit) & (abs(acceleration) < 0.08 * unit)
    table = pd.DataFrame(
        {
            "long_wick_trial_quick": quick,
            "long_wick_trial_long_term": long_term,
            "long_wick_trial_quick_signal": quick_signal,
            "long_wick_trial_slow_signal": slow_signal,
            "long_wick_trial_strong": strong.astype(int),
            "long_wick_trial_unusual": unusual.astype(int),
            "long_wick_trial_down": down.astype(int),
            "long_wick_trial_quiet": quiet.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


long_wick_trial.__doc__ = """
Name:
    Long Wick Trial

Description:
    Compare smoothed range against ATR. Separate strong EMA acceleration from atypical
    wick spreads and quiet bars.

Sources:
    Long Wick Trial by jaymaynard84, Pine v4, revision 178844 (MPL-2.0).
    https://www.tradingview.com/script/9ssHHN29/

Formula:
    quick = ema(high - low, length) - chart_atr(high, low, close, length)
    long_term = ema(high - low, slow) - chart_atr(high, low, close, slow)
    quick_signal = (quick + lag(quick, lag_bars)) / 2
    slow_signal = (long_term + lag(long_term, lag_bars)) / 2
    unit = chart_atr(high, low, close, length)
    basis = ema(close, 21)
    residual = basis - ema(basis, 55)
    acceleration = ema(residual - (lag(residual, 5) + lag(residual, 4) + lag(residual,
    3) + lag(residual, 2)) / 4, 3)
    spread = (quick + quick_signal) / 2
    strong = abs(acceleration) > 0.08 * unit
    unusual = (abs(acceleration) < 0.08 * unit) & (abs(spread) > 0.025 * unit) | (spread
    > 0.075 * unit)
    down = spread < -0.05 * unit
    quiet = (abs(spread) < 0.025 * unit) & (abs(acceleration) < 0.08 * unit)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=13, long_term=50, quick_signal=16, slow_signal=53.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Compare smoothed range against ATR. Separate strong EMA acceleration from atypical
    wick spreads and quiet bars.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 14.
    - slow (int): Slow in bars. Positive integer. Default is 51.
    - lag_bars (int): Lag bars in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns long_wick_trial_quick, long_wick_trial_long_term, long_wick_trial_quick_signal, long_wick_trial_slow_signal, long_wick_trial_strong, long_wick_trial_unusual, long_wick_trial_down, long_wick_trial_quiet.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    long_wick_trial_quick:
        Current value of ema(high - low, length) - chart_atr(high, low, close,
        length).
    long_wick_trial_long_term:
        Current value of ema(high - low, slow) - chart_atr(high, low, close, slow).
    long_wick_trial_quick_signal:
        Current value of (quick + lag(quick, lag_bars)) / 2.
    long_wick_trial_slow_signal:
        Current value of (long_term + lag(long_term, lag_bars)) / 2.
    long_wick_trial_strong:
        1 when true, otherwise 0. abs(acceleration) > 0.08 * unit.
    long_wick_trial_unusual:
        1 when true, otherwise 0. (abs(acceleration) < 0.08 * unit) & (abs(spread) >
        0.025 * unit) | (spread > 0.075 * unit).
    long_wick_trial_down:
        1 when true, otherwise 0. spread < -0.05 * unit.
    long_wick_trial_quiet:
        1 when true, otherwise 0. (abs(spread) < 0.025 * unit) & (abs(acceleration)
        < 0.08 * unit).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['long_wick_trial_quick', 'long_wick_trial_long_term', 'long_wick_trial_quick_signal', 'long_wick_trial_slow_signal', 'long_wick_trial_strong', 'long_wick_trial_unusual', 'long_wick_trial_down', 'long_wick_trial_quiet']] = bta.long_wick_trial(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.long_wick_trial(length=15, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("long_wick_trial", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(long_wick_trial)


if __name__ == "__main__":
    test()
