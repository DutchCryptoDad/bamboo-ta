"""Independent calculation for archive study 2764."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def swing_failure_pattern(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    lookback: int = 100,
    ignore: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate swing failure pattern at candle close."""
    positive(lookback=lookback, ignore=ignore)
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

    if ignore >= lookback:
        raise ValueError("ignore must be smaller than lookback")
    # A sweep below a prior low closes back above it, or a sweep above a prior high closes below
    # it. Exclude levels reached within the recent window.
    top = high.shift().rolling(lookback).max()
    bottom = low.shift().rolling(lookback).min()
    older_high = top > high.shift().rolling(ignore).max()
    older_low = bottom < low.shift().rolling(ignore).min()
    sfp_bull = older_low & (low < bottom) & (close > bottom)
    sfp_bear = older_high & (high > top) & (close < top)
    result = pd.DataFrame(
        {
            "sfp_bull": sfp_bull.astype(int),
            "sfp_bear": sfp_bear.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


swing_failure_pattern.__doc__ = """
Name:
    Swing Failure Pattern

Description:
    Require ignore below lookback. The reference level must predate the ignored
    bars.
    Earliest meaningful default value or event on a dense series: candle 101.

Sources:
    Greg_007, Pine Script v5, archive 2764, revision 2767.
    https://www.tradingview.com/script/oY9eHyso-Swing-Failure-Pattern/

Formula:
    A sweep below a prior low closes back above it, or a sweep above a prior high
    closes below it. Exclude levels reached within the recent window.

Availability:
    Leading missing rows on the default reference input: 0
    (sfp_bull, sfp_bear). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read sfp_bull, sfp_bear as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - lookback (int): Reference window. Default is 100.
    - ignore (int): Recent bars excluded. Default is 10.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns sfp_bull, sfp_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    sfp_bull:
        One when older_low & (low < bottom) & (close > bottom), otherwise zero.
    sfp_bear:
        One when older_high & (high > top) & (close < top), otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['sfp_bull', 'sfp_bear']
    df[columns] = bta.swing_failure_pattern(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.swing_failure_pattern(lookback=25, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.swing_failure_pattern(df['high'], df['low'], df['close'])
    feature = result['sfp_bull']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("swing_failure_pattern", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(swing_failure_pattern)


if __name__ == "__main__":
    test()
