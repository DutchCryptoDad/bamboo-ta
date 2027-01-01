"""Closed-bar calculation for archive study 133415."""

import pandas as pd

from bamboo_ta._pine_series import cross_down, cross_up, follow, highest, lowest
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def breakout_follow_through(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 20,
    atr_length: int = 14,
    buffer: float = 0.1,
    target: float = 1.5,
    failure: float = 1.0,
    max_bars: int = 30,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate breakout follow through."""
    positive(length=length, atr_length=atr_length, max_bars=max_bars)
    bounded(buffer, 0)
    bounded(target, 0)
    bounded(failure, 0)
    if min(target, failure) <= 0:
        raise ValueError("target and failure must be positive")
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

    # Track one buffered breakout at a time with fixed entry ATR, resolving failure before
    # target and timeout.
    unit = chart_atr(high, low, close, atr_length)
    up = cross_up(close - highest(high, length).shift() - buffer * unit)
    down = cross_down(close - lowest(low, length).shift() + buffer * unit)
    (
        bft_direction,
        bft_success,
        bft_failure,
        bft_expired,
        bft_up,
        bft_down,
        bft_up_ok,
        bft_down_ok,
    ) = follow(high, low, close, unit, up, down, target, failure, max_bars)
    result = pd.DataFrame(
        {
            "bft_direction": bft_direction.astype(int),
            "bft_success": bft_success.astype(int),
            "bft_failure": bft_failure.astype(int),
            "bft_expired": bft_expired.astype(int),
            "bft_up": bft_up.astype(int),
            "bft_down": bft_down.astype(int),
            "bft_up_ok": bft_up_ok.astype(int),
            "bft_down_ok": bft_down_ok.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


breakout_follow_through.__doc__ = """
Name:
    Breakout Follow Through

Description:
    Closed-bar outputs for Breakout Map - Follow-Through Stats.
    Event or state columns: bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok, bft_down_ok.

Sources:
    TradeVectorLabs, Pine Script v6, archive 133415, revision 234085.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/vtS5DJoD_Breakout%20Map%20-%20Follow-Through%20Stats.pine

Formula:
    Track one buffered breakout at a time with fixed entry ATR, resolving failure before target and timeout.

Availability:
    Leading missing rows on the default reference input: 0
    (bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok,
    bft_down_ok). A zero flag can precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read bft_direction alongside bft_success on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 20.
    - atr_length (int): Atr length in bars. Default is 14.
    - buffer (float): Buffer coefficient. Default is 0.1.
    - target (float): Target coefficient. Default is 1.5.
    - failure (float): Failure coefficient. Default is 1.0.
    - max_bars (int): Max bars in bars. Default is 30.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns bft_direction, bft_success, bft_failure, bft_expired, bft_up, bft_down, bft_up_ok, bft_down_ok.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    bft_direction:
        Calculation in local variables: bft_direction.astype(int)
    bft_success:
        Calculation in local variables: bft_success.astype(int)
    bft_failure:
        Calculation in local variables: bft_failure.astype(int)
    bft_expired:
        Calculation in local variables: bft_expired.astype(int)
    bft_up:
        Calculation in local variables: bft_up.astype(int)
    bft_down:
        Calculation in local variables: bft_down.astype(int)
    bft_up_ok:
        Calculation in local variables: bft_up_ok.astype(int)
    bft_down_ok:
        Calculation in local variables: bft_down_ok.astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['bft_direction', 'bft_success', 'bft_failure', 'bft_expired', 'bft_up', 'bft_down', 'bft_up_ok', 'bft_down_ok']
    df[columns] = bta.breakout_follow_through(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.breakout_follow_through(length=22, max_bars=5, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.breakout_follow_through(df['high'], df['low'], df['close'])
    feature = result['bft_direction']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("breakout_follow_through", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(breakout_follow_through)


if __name__ == "__main__":
    test()
