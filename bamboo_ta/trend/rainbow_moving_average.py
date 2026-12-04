# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe, calculate_sma

def rainbow_moving_average(
    close: pd.Series,
    length: int = 2,
    num_ribbons: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = ""
) -> pd.DataFrame:
    """Rainbow Moving Average."""
    close = verify_series(close, length * num_ribbons)
    offset = get_offset(offset)

    if close is None:
        return None

    ribbons = {}
    prev_sma = close

    for i in range(1, num_ribbons + 1):
        current_sma = calculate_sma(prev_sma, window=length)
        ribbons[f"{prefix}RAINBOW_{i}"] = current_sma
        prev_sma = current_sma

    df = pd.DataFrame(ribbons, index=close.index)

    return finalize_dataframe(df, offset=offset, fillna=fillna)


rainbow_moving_average.__doc__ = """
Name:
    Rainbow Moving Average

Description:
    Rainbow Charts use multiple moving averages calculated sequentially,
        where each MA is calculated on the previous MA rather than the price.
        This creates a "rainbow" effect that helps visualize trend strength
        and potential reversals.

        https://www.investopedia.com/articles/trading/06/rainbow.asp
        https://www.prorealcode.com/prorealtime-indicators/rainbow-oscillator/

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 2.
    - num_ribbons (int): Controls the num ribbons calculation. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``RAINBOW_1``, ``RAINBOW_2``, ``RAINBOW_3``, ``RAINBOW_4``, ``RAINBOW_5``, ``RAINBOW_6``, ``RAINBOW_7``, ``RAINBOW_8``, ``RAINBOW_9``, ``RAINBOW_10``.

Column meaning + practical usage:
    RAINBOW_1:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_2:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_3:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_4:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_5:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_6:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_7:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_8:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_9:
        Output component; interpret its level or state using the Description and Formula above.
    RAINBOW_10:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['RAINBOW_1', 'RAINBOW_2', 'RAINBOW_3', 'RAINBOW_4', 'RAINBOW_5', 'RAINBOW_6', 'RAINBOW_7', 'RAINBOW_8', 'RAINBOW_9', 'RAINBOW_10']
    df[columns] = bta.rainbow_moving_average(df['close'])

    # Method 2: Named result and individual column access
    result = bta.rainbow_moving_average(df['close'])
    df['custom_RAINBOW_1'] = result['RAINBOW_1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.rainbow_moving_average(df['close']).add_prefix('rainbow_moving_average_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.rainbow_moving_average()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'RAINBOW_1']].dropna()

More info:
    https://www.investopedia.com/articles/trading/06/rainbow.asp
    https://www.prorealcode.com/prorealtime-indicators/rainbow-oscillator/
"""

def test():
    """
    Test function for the rainbow_moving_average indicator.
    """
    from bamboo_ta import test_indicator
    test_indicator(globals()['rainbow_moving_average'])

if __name__ == "__main__":
    test()
