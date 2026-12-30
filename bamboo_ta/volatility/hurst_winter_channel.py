"""Bamboo TA calculations for hurst winter channel."""

# -*- coding: utf-8 -*-
# hurst_winter_channel.py

import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def hurst_winter_channel(
    close: pd.Series,
    na: float = 0.2,
    nb: float = 0.1,
    nc: float = 0.1,
    nd: float = 0.1,
    scalar: float = 1.0,
    channel_eval: bool = False,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Hurst Winter Channel."""
    close = verify_series(close, 2)
    offset = get_offset(offset)

    if close is None:
        return None

    series = close.reset_index(drop=True)
    length = len(series)

    middle = np.zeros(length)
    upper = np.zeros(length)
    lower = np.zeros(length)

    if channel_eval:
        width = np.zeros(length)
        pct_width = np.zeros(length)

    last_a = last_v = last_var = 0.0
    last_f = last_price = last_result = series.iloc[0]

    series_values = series.to_numpy()
    for i in range(length):
        price = series_values[i]
        F = (1.0 - na) * (last_f + last_v + 0.5 * last_a) + na * price
        V = (1.0 - nb) * (last_v + last_a) + nb * (F - last_f)
        A = (1.0 - nc) * last_a + nc * (V - last_v)

        middle[i] = F + V + 0.5 * A

        var = (1.0 - nd) * last_var + nd * (last_price - last_result) ** 2
        stddev = np.sqrt(var)
        upper[i] = middle[i] + scalar * stddev
        lower[i] = middle[i] - scalar * stddev

        if channel_eval:
            width[i] = upper[i] - lower[i]
            if width[i] > 0:
                pct_width[i] = (price - lower[i]) / width[i]
            else:
                pct_width[i] = 0.5

        last_price = price
        last_a = A
        last_f = F
        last_v = V
        last_var = var
        last_result = middle[i]

    data = {
        "hwc_middle": middle,
        "hwc_upper": upper,
        "hwc_lower": lower,
    }

    if channel_eval:
        data["hwc_width"] = width
        data["hwc_pct_width"] = pct_width

    result = pd.DataFrame(data, index=close.index)

    if prefix:
        result.columns = [f"{prefix}_{col}" for col in result.columns]

    return finalize_dataframe(result, offset=offset, fillna=fillna)


hurst_winter_channel.__doc__ = """
Name:
    Hurst Winter Channel

Description:
    Hurst-Winter Channel (HWC)

Sources:
    Bamboo TA implementation in bamboo_ta.volatility.hurst_winter_channel. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    series = close.reset_index(drop=True)
    series_values = series.to_numpy()
    F = (1.0 - na) * (last_f + last_v + 0.5 * last_a) + na * price
    V = (1.0 - nb) * (last_v + last_a) + nb * (F - last_f)
    A = (1.0 - nc) * last_a + nc * (V - last_v)
    middle[i] = F + V + 0.5 * A
    var = (1.0 - nd) * last_var + nd * (last_price - last_result) ** 2
    stddev = np.sqrt(var)

Availability:
    Leading missing rows on the default reference input: 0
    (hwc_middle, hwc_upper, hwc_lower).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - close (pandas.Series): Closing prices.
    - na (float): Used in 1.0 - na. Default is 0.2.
    - nb (float): Used in 1.0 - nb. Default is 0.1.
    - nc (float): Used in 1.0 - nc. Default is 0.1.
    - nd (float): Used in 1.0 - nd. Default is 0.1.
    - scalar (float): Scale factor applied to the calculation. Default is 1.0.
    - channel_eval (bool): Enable the channel eval option when true. Default is False.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``hwc_middle``, ``hwc_upper``, ``hwc_lower``.

Column meaning + practical usage:
    hwc_middle:
        Central reference line for measuring displacement within the channel.
    hwc_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    hwc_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['hwc_middle', 'hwc_upper', 'hwc_lower']
    df[columns] = bta.hurst_winter_channel(df['close'])

    # Method 2: Named result and individual column access
    result = bta.hurst_winter_channel(df['close'])
    df['custom_hwc_middle'] = result['hwc_middle']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.hurst_winter_channel(df['close']).add_prefix('hurst_winter_channel_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.hurst_winter_channel()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'hwc_upper', 'hwc_lower']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("hurst_winter_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the hurst_winter_channel indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the hurst_winter_channel indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["hurst_winter_channel"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
