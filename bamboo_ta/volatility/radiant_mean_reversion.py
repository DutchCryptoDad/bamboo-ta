"""Closed-bar calculation for archive study 29129."""

import pandas as pd

from bamboo_ta._pine_stats import hull, ratio, weighted
from bamboo_ta._pine_series import cross_down, cross_up
from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def radiant_mean_reversion(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 21,
    multiplier: float = 2.0,
    smoothing: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate radiant mean reversion."""
    positive(length=length, smoothing=smoothing)
    bounded(multiplier, 0)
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

    # Weighted mean of price position within Hull and ATR bands with crossings at 20 and 80.
    width = chart_atr(high, low, close, length) * multiplier
    center = hull(close, length)
    radiant = weighted(100 * ratio(close - center + width, 2 * width), smoothing)
    radiant_buy = cross_up(radiant - 20)
    radiant_sell = cross_down(radiant - 80)
    result = pd.DataFrame(
        {
            "radiant": radiant,
            "radiant_buy": radiant_buy.astype(int),
            "radiant_sell": radiant_sell.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


radiant_mean_reversion.__doc__ = """
Name:
    Radiant Mean Reversion

Description:
    Closed-bar outputs for Radiant Mean Reversion Channels [Pineify].
    First finite candle on the reference path (one-based):
    radiant=26.
    Event or state columns: radiant_buy, radiant_sell.

Sources:
    Pineify, Pine Script v6, archive 29129, revision 54491.
    https://github.com/eddiebelaval/openclaw-tradingview/blob/22db21575d57acd50c5faebc9e949d9767527928/pinescript/momentum/radiant-mean-reversion-channels-pineify.pine

Formula:
    Weighted mean of price position within Hull and ATR bands with crossings at 20 and 80.

Availability:
    Leading missing rows on the default reference input: 25
    (radiant); 0 (radiant_buy, radiant_sell). A zero flag can precede valid inputs. Evaluate
    signals on closed candles.

Interpretation:
    Read radiant_buy, radiant_sell as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - length (int): Length in bars. Default is 21.
    - multiplier (float): Multiplier coefficient. Default is 2.0.
    - smoothing (int): Smoothing in bars. Default is 3.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns radiant, radiant_buy, radiant_sell.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    radiant:
        Calculation in local variables: weighted(100 * ratio(close - center + width, 2 * width),
        smoothing)
    radiant_buy:
        One when cross_up(radiant - 20), otherwise zero.
    radiant_sell:
        One when cross_down(radiant - 80), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['radiant', 'radiant_buy', 'radiant_sell']
    df[columns] = bta.radiant_mean_reversion(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.radiant_mean_reversion(length=23, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.radiant_mean_reversion(df['high'], df['low'], df['close'])
    feature = result['radiant']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("radiant_mean_reversion", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(radiant_mean_reversion)


if __name__ == "__main__":
    test()
