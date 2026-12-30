"""Bamboo TA calculations for expanded cloud."""

# -*- coding: utf-8 -*-
# expanded_cloud.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def expanded_cloud(
    close: pd.Series,
    length: int = 20,
    expansion_pct: float = 50.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Expanded Cloud."""
    length = max(int(length), 1)
    reactivity = expansion_pct / 100.0

    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    source_values = close.to_numpy()

    upper = close.rolling(window=length, min_periods=1).max()
    lower = close.rolling(window=length, min_periods=1).min()

    max_expansion = np.zeros(len(close))
    min_expansion = np.zeros(len(close))
    trend = np.zeros(len(close), dtype=int)

    max_expansion[0] = source_values[0]
    min_expansion[0] = source_values[0]
    trend[0] = 0

    upper_values = upper.to_numpy()
    lower_values = lower.to_numpy()
    for i in range(1, len(close)):
        prev_upper = upper_values[i - 1]
        prev_lower = lower_values[i - 1]

        upper_change = upper_values[i] - prev_upper if not pd.isna(prev_upper) else 0.0
        lower_change = lower_values[i] - prev_lower if not pd.isna(prev_lower) else 0.0
        lower_decrease = max(prev_lower - lower_values[i], 0.0) if not pd.isna(prev_lower) else 0.0
        upper_increase = max(upper_values[i] - prev_upper, 0.0) if not pd.isna(prev_upper) else 0.0

        max_expansion[i] = max(
            source_values[i],
            max_expansion[i - 1] + upper_change - lower_decrease * reactivity,
        )
        min_expansion[i] = min(
            source_values[i],
            min_expansion[i - 1] + lower_change + upper_increase * reactivity,
        )

        prev_lower_expansion = min_expansion[i - 1]
        prev_upper_expansion = max_expansion[i - 1]
        if min_expansion[i] != lower_values[i] and prev_lower_expansion == prev_lower:
            trend[i] = 1
        elif max_expansion[i] != upper_values[i] and prev_upper_expansion == prev_upper:
            trend[i] = -1
        else:
            trend[i] = trend[i - 1]

    expansion_source = np.where(trend == 1, upper, lower)
    trend_shifted = np.roll(trend, 1)
    trend_change_up = (trend > trend_shifted) & (np.arange(len(trend)) > 0)
    trend_change_down = (trend < trend_shifted) & (np.arange(len(trend)) > 0)

    signal = np.full(len(close), np.nan)
    signal[trend_change_up] = lower.values[trend_change_up]
    signal[trend_change_down] = upper.values[trend_change_down]

    columns = {
        "ec_upper": upper,
        "ec_lower": lower,
        "ec_upper_expansion": pd.Series(max_expansion, index=close.index),
        "ec_lower_expansion": pd.Series(min_expansion, index=close.index),
        "ec_expansion_source": pd.Series(expansion_source, index=close.index),
        "ec_trend": pd.Series(trend, index=close.index, dtype=int),
        "ec_signal": pd.Series(signal, index=close.index),
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )
    return result


expanded_cloud.__doc__ = """
Name:
    Expanded Cloud

Description:
    The Expanded Cloud indicator creates dynamic support and resistance bands that expand
        based on price volatility and trend changes. It calculates rolling highs and lows over
        a specified period, then applies an expansion algorithm that adjusts these bands based
        on price movements and a reactivity parameter. The indicator identifies trend changes
        when the expanded bands interact with the rolling bands in specific ways.
        The tool is super easy to use. Traders can identify bigger or smaller trends just by adjusting the length from the settings panel.
        Trend identification is based on Donchian Channels. An uptrend is indicated when the cloud is located below the price, while a downtrend is indicated when the cloud is above it.
        The expansion percentage allows traders to control the sensitivity of the bands to price changes, making it a versatile tool for various trading strategies.
        This is a Python implementation of the LuxAlgo Expanded Cloud indicator from TradingView.

        https://www.tradingview.com/script/7FJ0Xvpe-Expanded-Cloud-LuxAlgo/

Sources:
    Bamboo TA implementation in bamboo_ta.trend.expanded_cloud. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    reactivity = expansion_pct / 100.0
    source_values = close.to_numpy()
    upper = close.rolling(window=length, min_periods=1).max()
    lower = close.rolling(window=length, min_periods=1).min()
    upper_values = upper.to_numpy()
    lower_values = lower.to_numpy()
    prev_upper = upper_values[i - 1]
    prev_lower = lower_values[i - 1]

Availability:
    Leading missing rows on the default reference input: 0
    (ec_upper, ec_lower, ec_upper_expansion, ec_lower_expansion, ec_expansion_source,
    ec_trend); 1 (ec_signal).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 20.
    - expansion_pct (float): Used in expansion_pct / 100.0. Default is 50.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``ec_upper``, ``ec_lower``, ``ec_upper_expansion``, ``ec_lower_expansion``, ``ec_expansion_source``, ``ec_trend``, ``ec_signal``.

Column meaning + practical usage:
    ec_upper:
        Upper boundary. Compare the input with this level to identify excursions above the band.
    ec_lower:
        Lower boundary. Compare the input with this level to identify excursions below the band.
    ec_upper_expansion:
        Calculation in local variables: pd.Series(max_expansion, index=close.index)
    ec_lower_expansion:
        Calculation in local variables: pd.Series(min_expansion, index=close.index)
    ec_expansion_source:
        Calculation in local variables: pd.Series(expansion_source, index=close.index)
    ec_trend:
        Calculation in local variables: pd.Series(trend, index=close.index, dtype=int)
    ec_signal:
        Calculation in local variables: pd.Series(signal, index=close.index)

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['ec_upper', 'ec_lower', 'ec_upper_expansion', 'ec_lower_expansion', 'ec_expansion_source', 'ec_trend', 'ec_signal']
    df[columns] = bta.expanded_cloud(df['close'])

    # Method 2: Named result and individual column access
    result = bta.expanded_cloud(df['close'])
    df['custom_ec_upper'] = result['ec_upper']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.expanded_cloud(df['close']).add_prefix('expanded_cloud_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.expanded_cloud()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'ec_upper', 'ec_lower']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("expanded_cloud", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingview.com/script/7FJ0Xvpe-Expanded-Cloud-LuxAlgo/
"""


def test():
    """
    Test function for the expanded_cloud indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the expanded_cloud indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["expanded_cloud"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
