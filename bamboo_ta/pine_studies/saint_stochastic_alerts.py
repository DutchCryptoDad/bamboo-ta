"""Saint stochastic alerts on closed candles."""

import pandas as pd

from bamboo_ta._pine_series import cross_up, mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.pine_studies._windows import stoch
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def saint_stochastic_alerts(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 9,
    smooth: int = 3,
    signal: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Detect stochastic entries beyond 80 and 20 and crossings of the smoothed signal line."""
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
    quick = mean(stoch(close, high, low, length), smooth)
    slow = mean(quick, signal)
    overbought = cross_up(quick - 80)
    oversold = cross_up(20 - quick)
    change = cross_up(quick - slow) | cross_up(slow - quick)
    table = pd.DataFrame(
        {
            "saint_stochastic_alerts_quick": quick,
            "saint_stochastic_alerts_slow": slow,
            "saint_stochastic_alerts_overbought": overbought.astype(int),
            "saint_stochastic_alerts_oversold": oversold.astype(int),
            "saint_stochastic_alerts_change": change.astype(int),
        },
        index=high.index,
    )
    if prefix:
        table = table.add_prefix(f"{prefix}_")
    return finalize_dataframe(table, offset=get_offset(offset), fillna=fillna)


saint_stochastic_alerts.__doc__ = """
Name:
    Saint Stochastic Alerts

Description:
    Detect stochastic entries beyond 80 and 20 and crossings of the smoothed signal
    line.

Sources:
    SSTO by Saint by Krittapon, Pine v5, revision 3248 (MPL-2.0).
    https://www.tradingview.com/script/NCvzbl58-SSTO-by-Saint/

Formula:
    quick = mean(stoch(close, high, low, length), smooth)
    slow = mean(quick, signal)
    overbought = cross_up(quick - 80)
    oversold = cross_up(20 - quick)
    change = cross_up(quick - slow) | cross_up(slow - quick)

Availability:
    Closed candles only. Zero-based first observations in the reference sample:
    quick=2, slow=4.
    Zero flags may precede usable observations. Undefined ratios are missing.

Interpretation:
    Detect stochastic entries beyond 80 and 20 and crossings of the smoothed signal
    line.
    EMA starts at the first observation. Extrema use available history.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Positive integer. Default is 9.
    - smooth (int): Smooth in bars. Positive integer. Default is 3.
    - signal (int): Signal in bars. Positive integer. Default is 3.
    - offset (int): Row shift. Default is 0.
    - fillna (bool | float | str | None): Optional replacement after shifting. Default is None.
    - prefix (str): Optional column prefix. Default is ''.

Returns:
    pd.DataFrame: Columns saint_stochastic_alerts_quick, saint_stochastic_alerts_slow, saint_stochastic_alerts_overbought, saint_stochastic_alerts_oversold, saint_stochastic_alerts_change.
    Empty input returns None. A prefix adds prefix_ to every column.

Column meaning + practical usage:
    saint_stochastic_alerts_quick:
        Current value of mean(stoch(close, high, low, length), smooth).
    saint_stochastic_alerts_slow:
        Current value of mean(quick, signal).
    saint_stochastic_alerts_overbought:
        1 when true, otherwise 0. cross_up(quick - 80).
    saint_stochastic_alerts_oversold:
        1 when true, otherwise 0. cross_up(20 - quick).
    saint_stochastic_alerts_change:
        1 when true, otherwise 0. cross_up(quick - slow) | cross_up(slow - quick).

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['saint_stochastic_alerts_quick', 'saint_stochastic_alerts_slow', 'saint_stochastic_alerts_overbought', 'saint_stochastic_alerts_oversold', 'saint_stochastic_alerts_change']] = bta.saint_stochastic_alerts(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed table with one alternative setting
    alternate = df.bta.saint_stochastic_alerts(length=10, prefix="alt", lookahead=False)
    joined = df.join(alternate)

    # Method 3: Keep a named result in a pipeline
    pipeline = bta.IndicatorPipeline()
    pipeline.add("saint_stochastic_alerts", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Only the described numerical profile is included. Rendering and orders are excluded.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(saint_stochastic_alerts)


if __name__ == "__main__":
    test()
