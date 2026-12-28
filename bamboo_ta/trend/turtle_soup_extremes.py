"""Independent calculation for archive study 1379."""
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def turtle_soup_extremes(
    high: pd.Series,
    low: pd.Series,
    period: int = 20,
    quiet: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate turtle soup extremes at candle close."""
    positive(period=period, quiet=quiet)
    if any(verify_series(x, 1) is None for x in (high, low,)):
        return None
    high = high.astype(float)
    low = low.astype(float)

    upper = high.eq(high.rolling(period).max())
    lower = low.eq(low.rolling(period).min())
    clear = (upper | lower).shift().rolling(quiet).sum().eq(0)
    turtle_high = upper & clear
    turtle_low = lower & clear
    result = pd.DataFrame({
        "turtle_high": turtle_high.astype(int),
        "turtle_low": turtle_low.astype(int),
    })
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


turtle_soup_extremes.__doc__ = """
Name:
    Turtle Soup Indicator

Description:
    The original uses 20 bars and four quiet candles. No close rejection is
    required.
    Earliest meaningful default value or event on a dense series: candle 20.

Sources:
    kulturdesken, Pine Script v5, archive 1379, revision 1380.
    https://www.tradingview.com/script/28gN99Tw-Turtle-Soup-Indicator/

Formula:
    Mark a rolling high or low only after consecutive bars without either extreme.
    Ties count as touches.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - period (int): Trailing period. Default is 20.
    - quiet (int): Required quiet candles. Default is 4.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns turtle_high, turtle_low.
    Empty input returns None. A prefix adds prefix_ to each column.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['turtle_high', 'turtle_low']
    df[columns] = bta.turtle_soup_extremes(df['high'], df['low'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.turtle_soup_extremes(period=12, prefix='alt', lookahead=False)
    df = df.join(study)

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(turtle_soup_extremes)


if __name__ == "__main__":
    test()
