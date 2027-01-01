"""Closed-bar calculation for archive study 50230."""

import pandas as pd

from bamboo_ta._pine_stats import ratio
from bamboo_ta._pine_series import slope
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def volume_supported_regression(
    open_: pd.Series,
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    fast: int = 20,
    slow: int = 50,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate volume supported regression."""
    positive(fast=fast, slow=slow)
    if min(fast, slow) < 2:
        raise ValueError("At least two observations required")
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Scaled price slopes and short and long slopes of wick-adjusted directional volume.
    body = (close - open_).abs()
    wick = high - low - body
    buy = volume * ratio(wick / 2 + body.where(close >= open_, 0), wick + body).fillna(0.5)
    sell = volume * ratio(wick / 2 + body.where(close < open_, 0), wick + body).fillna(0.5)
    vsr_fast = slope(close, fast) * fast
    vsr_slow = slope(close, slow) * slow
    vsr_buy = slope(buy, fast)
    vsr_sell = slope(sell, fast)
    vsr_buy_long = slope(buy, slow)
    vsr_sell_long = slope(sell, slow)
    result = pd.DataFrame(
        {
            "vsr_fast": vsr_fast,
            "vsr_slow": vsr_slow,
            "vsr_buy": vsr_buy,
            "vsr_sell": vsr_sell,
            "vsr_buy_long": vsr_buy_long,
            "vsr_sell_long": vsr_sell_long,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


volume_supported_regression.__doc__ = """
Name:
    Volume Supported Regression

Description:
    Closed-bar outputs for TTB Volume-Supported Linear Regression Trend.
    First finite candle on the reference path (one-based):
    vsr_fast=20, vsr_slow=50, vsr_buy=20, vsr_sell=20, vsr_buy_long=50, vsr_sell_long=50.

Sources:
    LonesomeTheBlue, Pine Script v5, archive 50230, revision 91925.
    https://github.com/btcjon/pine/blob/256c5497a9a9a9dc5eecf58ed91b5f1c78edacd0/archive/TTB_VSLRT.pine

Formula:
    Scaled price slopes and short and long slopes of wick-adjusted directional volume.

Availability:
    Leading missing rows on the default reference input: 19
    (vsr_fast, vsr_buy, vsr_sell); 49 (vsr_slow, vsr_buy_long, vsr_sell_long). A zero flag can
    precede valid inputs. Evaluate signals on closed candles.

Interpretation:
    Read vsr_buy, vsr_sell, vsr_buy_long, vsr_sell_long as directional conditions. Check the
    preceding candle to distinguish a new activation from a continuing condition.

Parameters:
    - open_ (pd.Series): Candle open values.
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - fast (int): Fast in bars. Default is 20.
    - slow (int): Slow in bars. Default is 50.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns vsr_fast, vsr_slow, vsr_buy, vsr_sell, vsr_buy_long, vsr_sell_long.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    vsr_fast:
        Calculation in local variables: slope(close, fast) * fast
    vsr_slow:
        Calculation in local variables: slope(close, slow) * slow
    vsr_buy:
        Calculation in local variables: slope(buy, fast)
    vsr_sell:
        Calculation in local variables: slope(sell, fast)
    vsr_buy_long:
        Calculation in local variables: slope(buy, slow)
    vsr_sell_long:
        Calculation in local variables: slope(sell, slow)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['vsr_fast', 'vsr_slow', 'vsr_buy', 'vsr_sell', 'vsr_buy_long', 'vsr_sell_long']
    df[columns] = bta.volume_supported_regression(df['open'], df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.volume_supported_regression(fast=22, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.volume_supported_regression(df['open'], df['high'], df['low'], df['close'], df['volume'])
    feature = result['vsr_fast']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("volume_supported_regression", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(volume_supported_regression)


if __name__ == "__main__":
    test()
