"""Closed-bar calculation for archive study 4534."""

import pandas as pd

from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def third_day_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate third day breakout."""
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

    # Inside candle followed by a close at or beyond the mother range.
    td_inside = (high <= high.shift()) & (low >= low.shift())
    prior = td_inside.shift(fill_value=False)
    td_bull = prior & (close >= high.shift(2))
    td_bear = prior & (close <= low.shift(2))
    result = pd.DataFrame(
        {
            "td_inside": td_inside.astype(int),
            "td_bull": td_bull.astype(int),
            "td_bear": td_bear.astype(int),
        },
        index=high.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


third_day_breakout.__doc__ = """
Name:
    Third Day Breakout

Description:
    Closed-bar outputs for 3rd day breakout.
    Event or state columns: td_inside, td_bull, td_bear.

Sources:
    aforanand22, Pine Script v4, archive 4534, revision 4548.
    https://www.tradingview.com/script/b8GdweuL-3rd-day-breakout/

Formula:
    Inside candle followed by a close at or beyond the mother range.

Availability:
    Leading missing rows on the default reference input: 0
    (td_inside, td_bull, td_bear). A zero flag can precede valid inputs. Evaluate signals on
    closed candles.

Interpretation:
    Read td_bull, td_bear as directional conditions. Check the preceding candle to distinguish
    a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns td_inside, td_bull, td_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    td_inside:
        One when (high <= high.shift()) & (low >= low.shift()), otherwise zero.
    td_bull:
        One when prior & (close >= high.shift(2)), otherwise zero.
    td_bear:
        One when prior & (close <= low.shift(2)), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['td_inside', 'td_bull', 'td_bear']
    df[columns] = bta.third_day_breakout(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.third_day_breakout(prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.third_day_breakout(df['high'], df['low'], df['close'])
    feature = result['td_inside']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("third_day_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. History-dependent levels can be NaN during warm-up.
    See Expansion 003 for timing, smoothing and reference settings.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(third_day_breakout)


if __name__ == "__main__":
    test()
