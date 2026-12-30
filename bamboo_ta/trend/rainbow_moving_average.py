"""Bamboo TA calculations for rainbow moving average."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe, calculate_sma


def rainbow_moving_average(
    close: pd.Series,
    length: int = 2,
    num_ribbons: int = 10,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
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

Sources:
    Bamboo TA implementation in bamboo_ta.trend.rainbow_moving_average. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    current_sma = calculate_sma(prev_sma, window=length)

Availability:
    Leading missing rows on the default reference input: 1
    (RAINBOW_1); 2 (RAINBOW_2); 3 (RAINBOW_3); 4 (RAINBOW_4); 5 (RAINBOW_5); 6 (RAINBOW_6); 7
    (RAINBOW_7); 8 (RAINBOW_8); 9 (RAINBOW_9); 10 (RAINBOW_10).

Interpretation:
    Read RAINBOW_1 alongside RAINBOW_2 on the same row. The individual fields are described
    below.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 2.
    - num_ribbons (int): Used in num_ribbons + 1. Default is 10.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``RAINBOW_1``, ``RAINBOW_2``, ``RAINBOW_3``, ``RAINBOW_4``, ``RAINBOW_5``, ``RAINBOW_6``, ``RAINBOW_7``, ``RAINBOW_8``, ``RAINBOW_9``, ``RAINBOW_10``.

Column meaning + practical usage:
    RAINBOW_1:
        Smoothing stage 1. Compare neighboring stages for separation.
    RAINBOW_2:
        Smoothing stage 2. Compare neighboring stages for separation.
    RAINBOW_3:
        Smoothing stage 3. Compare neighboring stages for separation.
    RAINBOW_4:
        Smoothing stage 4. Compare neighboring stages for separation.
    RAINBOW_5:
        Smoothing stage 5. Compare neighboring stages for separation.
    RAINBOW_6:
        Smoothing stage 6. Compare neighboring stages for separation.
    RAINBOW_7:
        Smoothing stage 7. Compare neighboring stages for separation.
    RAINBOW_8:
        Smoothing stage 8. Compare neighboring stages for separation.
    RAINBOW_9:
        Smoothing stage 9. Compare neighboring stages for separation.
    RAINBOW_10:
        Smoothing stage 10. Compare neighboring stages for separation.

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

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("rainbow_moving_average", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/articles/trading/06/rainbow.asp
    https://www.prorealcode.com/prorealtime-indicators/rainbow-oscillator/
"""


def test():
    """
    Test function for the rainbow_moving_average indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["rainbow_moving_average"])


if __name__ == "__main__":
    test()
