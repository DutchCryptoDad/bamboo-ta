"""Closed-bar Directional Volume Average calculation for Expansion 004."""

import pandas as pd

from bamboo_ta._pine_series import mean
from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def directional_volume_average(
    open_: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    length: int = 7,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate Directional Volume Average."""
    positive(length=length)
    if any(
        verify_series(x, 1) is None
        for x in (
            open_,
            close,
            volume,
        )
    ):
        return None
    open_ = open_.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Average volume separately for bullish and bearish candles. Dojis contribute zero to both.
    dva_up = mean(volume.where(close > open_, 0.0).where(close.notna() & open_.notna()), length)
    dva_down = mean(volume.where(close < open_, 0.0).where(close.notna() & open_.notna()), length)
    result = pd.DataFrame(
        {
            "dva_up": dva_up,
            "dva_down": dva_down,
        },
        index=open_.index,
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


directional_volume_average.__doc__ = """
Name:
    Directional Volume Average

Description:
    Average volume separately for bullish and bearish candles. Dojis contribute zero to both.
    First non-missing values on the default reference path (one-based): dva_up=7, dva_down=7.

Sources:
    mfgfund, Pine Script v5, archive 251, revision 251 (MPL-2.0).
    https://www.tradingview.com/script/vbCQ6dwt-Moving-Average-of-Volume-for-Up-and-Down-Closes/

Formula:
    Average volume separately for bullish and bearish candles. Dojis contribute zero to both.

Availability:
    Leading missing rows on the default reference input: 6
    (dva_up, dva_down). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read dva_up alongside dva_down on the same row. The individual fields are described below.

Parameters:
    - open_ (pd.Series): Candle open values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - length (int): Length in bars. Default is 7.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns dva_up, dva_down.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    dva_up:
        Calculation in local variables: mean(volume.where(close > open_, 0.0).where(close.notna()
        & open_.notna()), length)
    dva_down:
        Calculation in local variables: mean(volume.where(close < open_, 0.0).where(close.notna()
        & open_.notna()), length)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    df[['dva_up', 'dva_down']] = bta.directional_volume_average(df['open'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with explicit options
    study = df.bta.directional_volume_average(length=10, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.directional_volume_average(df['open'], df['close'], df['volume'])
    feature = result['dva_up']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("directional_volume_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Use completed candles. Undefined ratios remain missing. Signals are zero
    before their conditions can be evaluated. Extrema use available history.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(directional_volume_average)


if __name__ == "__main__":
    test()
