"""Closed-bar calculation for archive study 58886."""

import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def trending_highs_lows(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate trending highs lows."""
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

    # Separate joint high and low advances or declines from opposing close reversals.
    thl_reverse_up = (close > close.shift()) & (low < low.shift())
    thl_reverse_down = (close < close.shift()) & (high > high.shift())
    thl_bull = (high > high.shift()) & (low > low.shift()) & ~thl_reverse_down
    thl_bear = (high < high.shift()) & (low < low.shift()) & ~thl_reverse_up
    result = pd.DataFrame(
        {
            "thl_bull": thl_bull.astype(int),
            "thl_bear": thl_bear.astype(int),
            "thl_reverse_up": thl_reverse_up.astype(int),
            "thl_reverse_down": thl_reverse_down.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


trending_highs_lows.__doc__ = """
Name:
    Trending Highs Lows

Description:
    Closed-bar outputs for Trending Highs and Lows.
    Event or state columns: thl_bull, thl_bear, thl_reverse_up, thl_reverse_down.

Sources:
    glenrutherford4, Pine Script v5, archive 58886, revision 124718.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/github/glenr4/TradingScripts/Pine%20scripts/Trending%20highs%20and%20lows.pine

Formula:
    Separate joint high and low advances or declines from opposing close reversals.

Availability:
    Leading missing rows on the default reference input: 0
    (thl_bull, thl_bear, thl_reverse_up, thl_reverse_down). A zero flag can precede valid
    inputs. Evaluate signals on closed candles.

Interpretation:
    Read thl_bull, thl_bear as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns thl_bull, thl_bear, thl_reverse_up, thl_reverse_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    thl_bull:
        One when (high > high.shift()) & (low > low.shift()) & ~thl_reverse_down, otherwise zero.
    thl_bear:
        One when (high < high.shift()) & (low < low.shift()) & ~thl_reverse_up, otherwise zero.
    thl_reverse_up:
        One when (close > close.shift()) & (low < low.shift()), otherwise zero.
    thl_reverse_down:
        One when (close < close.shift()) & (high > high.shift()), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['thl_bull', 'thl_bear', 'thl_reverse_up', 'thl_reverse_down']
    df[columns] = bta.trending_highs_lows(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.trending_highs_lows(prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.trending_highs_lows(df['high'], df['low'], df['close'])
    feature = result['thl_bull']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trending_highs_lows", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(trending_highs_lows)


if __name__ == "__main__":
    test()
