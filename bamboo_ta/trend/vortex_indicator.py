"""Vortex Indicator (Series-first API)."""

import pandas as pd

from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def vortex_indicator(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    length: int = 14,
    drift: int = 1,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Vortex Indicator."""
    length = max(int(length), 1)
    drift = max(int(drift), 1)

    high = verify_series(high, length + drift)
    low = verify_series(low, length + drift)
    close = verify_series(close, length + drift)

    if high is None or low is None or close is None:
        return None

    offset = get_offset(offset)

    prev_close = close.shift(1)
    tr_components = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    )
    true_range = tr_components.max(axis=1)
    tr_sum = true_range.rolling(window=length).sum()

    vm_plus = (high - low.shift(drift)).abs()
    vm_minus = (low - high.shift(drift)).abs()
    vm_plus_sum = vm_plus.rolling(window=length).sum()
    vm_minus_sum = vm_minus.rolling(window=length).sum()

    vi_plus = vm_plus_sum / tr_sum
    vi_minus = vm_minus_sum / tr_sum

    result = pd.DataFrame(
        {
            "vi_plus": vi_plus,
            "vi_minus": vi_minus,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    result = finalize_dataframe(result, offset=offset, fillna=fillna)
    return result


vortex_indicator.__doc__ = """
Name:
    Vortex Indicator

Description:
    Vortex Indicator.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.vortex_indicator. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    drift = max(int(drift), 1)
    prev_close = close.shift(1)
    tr_components = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1)
    true_range = tr_components.max(axis=1)
    tr_sum = true_range.rolling(window=length).sum()
    vm_plus = (high - low.shift(drift)).abs()
    vm_minus = (low - high.shift(drift)).abs()
    vm_plus_sum = vm_plus.rolling(window=length).sum()

Availability:
    Leading missing rows on the default reference input: 14
    (vi_plus, vi_minus).

Interpretation:
    Read vi_plus alongside vi_minus on the same row. The individual fields are described
    below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 14.
    - drift (int): Distance in bars used for lagged comparisons. Default is 1.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``vi_plus``, ``vi_minus``.

Column meaning + practical usage:
    vi_plus:
        Calculation in local variables: vm_plus_sum / tr_sum
    vi_minus:
        Calculation in local variables: vm_minus_sum / tr_sum

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['vi_plus', 'vi_minus']
    df[columns] = bta.vortex_indicator(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.vortex_indicator(df['high'], df['low'], df['close'])
    df['custom_vi_plus'] = result['vi_plus']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.vortex_indicator(df['high'], df['low'], df['close']).add_prefix('vortex_indicator_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'vi_plus']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.vortex_indicator()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("vortex_indicator", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the vortex_indicator indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the vortex_indicator indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["vortex_indicator"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
