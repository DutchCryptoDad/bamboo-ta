"""Independent calculation for archive study 123878."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def filtered_false_breakout(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    volume: pd.Series,
    lookback: int = 5,
    volume_filter: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Calculate filtered false breakout at candle close."""
    positive(lookback=lookback)
    if not isinstance(volume_filter, (bool, np.bool_)):
        raise ValueError("volume_filter must be boolean")
    if any(
        verify_series(x, 1) is None
        for x in (
            high,
            low,
            close,
            volume,
        )
    ):
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)
    volume = volume.astype(float)

    # Test a local extreme two bars ago, a break on the previous bar and a return across that
    # level at this close.
    top, bottom = high.shift(2), low.shift(2)
    valid = volume.shift() > volume.shift(2) if volume_filter else True
    peak = top >= high.shift(3).rolling(lookback).max()
    trough = bottom <= low.shift(3).rolling(lookback).min()
    fbo_bull = trough & (low.shift() < bottom) & (close > bottom) & valid
    fbo_bear = peak & (high.shift() > top) & (close < top) & valid
    result = pd.DataFrame(
        {
            "fbo_bull": fbo_bull.astype(int),
            "fbo_bear": fbo_bear.astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


filtered_false_breakout.__doc__ = """
Name:
    Filtered False Breakout Detector

Description:
    When enabled the breakout volume must exceed the volume on the level bar.
    Earliest meaningful default value or event on a dense series: candle 8.

Sources:
    vikprimus, Pine Script v6, archive 123878, revision 222161.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/lV3NL7jO_Filtered%20False%20Breakout%20Detector.pine

Formula:
    Test a local extreme two bars ago, a break on the previous bar and a return
    across that level at this close.

Availability:
    Leading missing rows on the default reference input: 0
    (fbo_bull, fbo_bear). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read fbo_bull, fbo_bear as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - volume (pd.Series): Candle volume values.
    - lookback (int): Reference window. Default is 5.
    - volume_filter (bool): Require higher breakout volume. Default is True.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns fbo_bull, fbo_bear.
    Empty input returns None. A prefix adds prefix_ to each column.

Column meaning + practical usage:
    fbo_bull:
        One when trough & (low.shift() < bottom) & (close > bottom) & valid, otherwise zero.
    fbo_bear:
        One when peak & (high.shift() > top) & (close < top) & valid, otherwise zero.

Examples:
    import bamboo_ta as bta

    # Method 1: Direct assignment
    columns = ['fbo_bull', 'fbo_bear']
    df[columns] = bta.filtered_false_breakout(df['high'], df['low'], df['close'], df['volume'])

    # Method 2: Join a prefixed calculation with an alternate setting
    study = df.bta.filtered_false_breakout(lookback=8, prefix='alt', lookahead=False)
    df = df.join(study)

    # Method 3: Select an individual output
    result = bta.filtered_false_breakout(df['high'], df['low'], df['close'], df['volume'])
    feature = result['fbo_bull']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("filtered_false_breakout", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Values are available at candle close. Missing history produces NaN for
    unavailable levels and zero for unconfirmed events. See Expansion 002.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(filtered_false_breakout)


if __name__ == "__main__":
    test()
