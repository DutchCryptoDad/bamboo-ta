"""Independent calculation for archive study 125519."""

import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def monster_breakout_index(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 12,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate monster breakout index at candle close."""
    positive(period=period)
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

    # Compare the close with the previous rolling extremes of candle midpoints.
    window = ((high + low) / 2).shift().rolling(period)
    monster_direction = (close > window.max()).astype(int) - (close < window.min()).astype(int)
    result = pd.DataFrame(
        {
            "monster_direction": monster_direction,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


monster_breakout_index.__doc__ = """
Name:
    Monster Breakout Index

Description:
    Return +1 above the channel, -1 below it and zero inside or at equality.
    Earliest meaningful default value or event on a dense series: candle 13.

Sources:
    racer8, Pine Script v4, archive 125519, revision 224214.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/nFnRGiCl_Monster%20Breakout%20Index.pine

Formula:
    Compare the close with the previous rolling extremes of candle midpoints.

Availability:
    Leading missing rows on the default reference input: 0
    (monster_direction). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Use monster_direction as the Monster Breakout Index output. Compare consecutive valid
    observations on the original candle index.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing period. Default is 12.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns monster_direction.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    monster_direction:
        Calculation in local variables: (close > window.max()).astype(int) - (close <
        window.min()).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['monster_direction']
    df[columns] = bta.monster_breakout_index(df['high'], df['low'], df['close'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.monster_breakout_index(period=6, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.monster_breakout_index(df['high'], df['low'], df['close'])
    feature = result['monster_direction']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("monster_breakout_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(monster_breakout_index)


if __name__ == "__main__":
    test()
