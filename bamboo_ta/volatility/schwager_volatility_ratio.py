"""Independent calculation based on Volatility Ratio Jack D. Schwager by ceyhun."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_windows import bounded, positive
from bamboo_ta.utils import finalize_dataframe, get_offset, verify_series


def schwager_volatility_ratio(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 13,
    threshold: float = 0.6,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame | None:
    """Compare true range with the multi-candle range from candle 14 by default."""
    positive(period=period)
    bounded(threshold, 0)
    # Include the close period bars ago in the trailing extremes. Divide current true range by
    # their difference. Filter crossings using five closes.
    required = period + 1
    high = verify_series(high, required)
    low = verify_series(low, required)
    close = verify_series(close, required)
    if high is None or low is None or close is None:
        return None
    high = high.astype(float)
    low = low.astype(float)
    close = close.astype(float)

    prior = close.shift()
    span = np.maximum(high, prior) - np.minimum(low, prior)
    anchor = close.shift(period)
    ceiling = np.maximum(high.rolling(period).max(), anchor)
    floor = np.minimum(low.rolling(period).min(), anchor)
    ratio = span / (ceiling - floor).where(ceiling > floor)
    previous = ratio.shift()
    up = (previous <= threshold) & (ratio > threshold)
    down = (previous >= threshold) & (ratio < threshold)
    recent = close.rolling(5, min_periods=1)
    result = pd.DataFrame(
        {
            "schwager_ratio": ratio,
            "buy_signal": (up & (close > recent.min())).astype(int),
            "sell_signal": (down & (close < recent.max())).astype(int),
        }
    )
    if prefix:
        result = result.add_prefix(f"{prefix}_")
    return finalize_dataframe(result, offset=get_offset(offset), fillna=fillna)


schwager_volatility_ratio.__doc__ = """
Name:
    Volatility Ratio Jack D. Schwager

Description:
    Compare true range with the multi-candle range from candle 14 by default. Missing ranges and zero denominators suppress crossings.

Sources:
    ceyhun, Volatility Ratio Jack D. Schwager, Pine Script v4, revision 214012.
    https://github.com/yildizmurat/PinescriptDownloader/blob/408456835fcd8941b2cad29c0622fc4b47c894cd/downloaded/tradingview/eNn7Gh2i_Volatility%20Ratio%20Jack%20D.%20Schwager.pine

Formula:
    Include the close period bars ago in the trailing extremes. Divide current true range by their difference. Filter crossings using five closes.

Availability:
    Leading missing rows on the default reference input: 13
    (schwager_ratio); 0 (buy_signal, sell_signal). A zero flag can precede valid inputs.
    Evaluate signals on closed candles.

Interpretation:
    Read schwager_ratio alongside buy_signal on the same row. The individual fields are
    described below.

Parameters:
    - high (pd.Series): Candle high values.
    - low (pd.Series): Candle low values.
    - close (pd.Series): Candle close values.
    - period (int): Trailing range period. Default is 13.
    - threshold (float): Non-negative crossing level. Default is 0.6.
    - offset (int): Shift in rows. Default is 0.
    - fillna (bool | float | str | None): Optional fill after shifting. Default is None.
    - prefix (str): Optional label prefix. Default is ''.

Returns:
    pd.DataFrame: Columns schwager_ratio, buy_signal, sell_signal.
    Returns None for fewer than period + 1 rows.

Column meaning + practical usage:
    schwager_ratio:
        Calculation in local variables: span / (ceiling - floor).where(ceiling > floor)
    buy_signal:
        Calculation in local variables: (up & (close > recent.min())).astype(int)
    sell_signal:
        Calculation in local variables: (down & (close < recent.max())).astype(int)

Examples:
    import bamboo_ta as bta

    # Method 1: Direct multi-column assignment
    columns = ['schwager_ratio', 'buy_signal', 'sell_signal']
    df[columns] = bta.schwager_volatility_ratio(df['high'], df['low'], df['close'])

    # Method 2: Join with distinct labels
    result = bta.schwager_volatility_ratio(df['high'], df['low'], df['close'])
    df = df.join(result.add_prefix("study_"))

    # Method 3: Access the first output with an alternate window
    fast = df.bta.schwager_volatility_ratio(period=7, prefix='fast', lookahead=False)
    df['fast_value'] = fast['fast_schwager_ratio']

    # Method 4: Select an individual output
    result = bta.schwager_volatility_ratio(df['high'], df['low'], df['close'])
    feature = result['schwager_ratio']

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("schwager_volatility_ratio", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Each value uses only information available at candle close.
"""


def test() -> None:
    from bamboo_ta import test_indicator

    test_indicator(schwager_volatility_ratio)


if __name__ == "__main__":
    test()
