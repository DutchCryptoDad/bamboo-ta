"""Independent calculation based on Chandelier Exit by Rohit_Garg."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import bounded, chart_atr, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def chandelier_exit(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 22,
    mult: float = 3.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Two independent exit levels from candle 22 by default."""
    positive(period=period)
    bounded(mult, 1)
    # Subtract mult times SMA-seeded Wilder ATR from the trailing high and add the same distance
    # to the trailing low.
    required = period
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    if high is None or low is None or close is None:
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    distance = chart_atr(high, low, close, period) * mult
    result = pd.DataFrame(
        {
            "ce_long": high.rolling(period).max() - distance,
            "ce_short": low.rolling(period).min() + distance,
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


chandelier_exit.__doc__ = """
Name:
    Chandelier Exit

Description:
    Two independent exit levels from candle 22 by default. Levels can move in either direction. Missing extrema invalidate the window.

Sources:
    Rohit_Garg, Chandelier Exit, Pine Script v4, revision 203424.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/V8QhYACz_Chandelier%20Exit.pine

Formula:
    Subtract mult times SMA-seeded Wilder ATR from the trailing high and add the same distance to the trailing low.

Availability:
    Leading missing rows on the default reference input: 21
    (ce_long, ce_short). A zero flag can precede valid inputs. Evaluate signals on closed
    candles.

Interpretation:
    Read ce_long, ce_short as directional conditions. Check the preceding candle to
    distinguish a new activation from a continuing condition.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): High, low and Wilder ATR window. Default is 22.
    - mult (float): ATR distance multiplier, at least one. Default is 3.0.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns ce_long, ce_short.
    Returns None for fewer than period rows.

Column meaning + practical usage:
    ce_long:
        Calculation in local variables: high.rolling(period).max() - distance
    ce_short:
        Calculation in local variables: low.rolling(period).min() + distance

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['ce_long', 'ce_short']
    df[columns] = bta.chandelier_exit(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.chandelier_exit(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.chandelier_exit(period=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_ce_long']

    # Method 4: Select an individual output
    result = bta.chandelier_exit(df['high'], df['low'], df['close'])
    feature = result['ce_long']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("chandelier_exit", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Each value uses only information available at candle close.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(chandelier_exit)


if __name__ == "__main__":
    test()
