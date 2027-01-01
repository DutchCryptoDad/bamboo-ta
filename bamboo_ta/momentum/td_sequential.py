"""Bamboo TA calculations for td sequential."""

# -*- coding: utf-8 -*-
# td_sequential.py (refactored)
import pandas as pd
import numpy as np
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def td_sequential(
    close: pd.Series,
    asint: bool = False,
    show_all: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Td Sequential."""
    close = verify_series(close, 4)
    offset = get_offset(offset)

    if close is None:
        return None

    def true_sequence_count(series: pd.Series) -> float:
        index = series.where(series.eq(False)).last_valid_index()
        if index is None:
            return float(series.count())
        subset = series[series.index > index]
        return float(subset.count())

    def calc_td(series: pd.Series, is_up: bool) -> pd.Series:
        td_bool = series.diff(4) > 0 if is_up else series.diff(4) < 0
        if series.index.is_monotonic_increasing and series.index.is_unique:
            # Distance from the last false bar, capped at the original window.
            positions = np.arange(len(series))
            last_false = np.maximum.accumulate(np.where(td_bool, -1, positions))
            td_num = np.minimum(positions - last_false, 13).astype(float)
        else:
            # The original count compares index labels, not positions.
            td_num = np.where(
                td_bool,
                td_bool.rolling(13, min_periods=0).apply(true_sequence_count),
                0,
            )
        td_series = pd.Series(td_num, index=series.index)
        if show_all:
            td_series = td_series.mask(td_series == 0)
        else:
            td_series = td_series.mask(~td_series.between(6, 9))
        return td_series

    up_seq = calc_td(close, True)
    down_seq = calc_td(close, False)

    if asint:
        if up_seq.hasnans and down_seq.hasnans:
            up_seq = up_seq.fillna(0)
            down_seq = down_seq.fillna(0)
        up_seq = up_seq.astype(int)
        down_seq = down_seq.astype(int)

    columns = {
        "TD_UP": up_seq,
        "TD_DOWN": down_seq,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


td_sequential.__doc__ = """
Name:
    TD Sequential

Description:
    TD Sequential Indicator

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.td_sequential. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    subset = series[series.index > index]
    td_bool = series.diff(4) > 0 if is_up else series.diff(4) < 0
    positions = np.arange(len(series))
    last_false = np.maximum.accumulate(np.where(td_bool, -1, positions))
    td_num = np.where(td_bool, td_bool.rolling(13, min_periods=0).apply(true_sequence_count), 0)
    td_series = pd.Series(td_num, index=series.index)
    td_series = td_series.mask(td_series == 0)
    td_series = td_series.mask(~td_series.between(6, 9))

Availability:
    Leading missing rows on the default reference input: 4
    (TD_UP); 10 (TD_DOWN).

Interpretation:
    Read TD_UP alongside TD_DOWN on the same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - asint (bool): Return integer flags for conditions. Default is False.
    - show_all (bool): Enable the show all option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TD_UP``, ``TD_DOWN``.

Column meaning + practical usage:
    TD_UP:
        TD UP (TD Sequential). Access this field with result['TD_UP'].
    TD_DOWN:
        TD DOWN (TD Sequential). Access this field with result['TD_DOWN'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TD_UP', 'TD_DOWN']
    df[columns] = bta.td_sequential(df['close'])

    # Method 2: Named result and individual column access
    result = bta.td_sequential(df['close'])
    df['custom_TD_UP'] = result['TD_UP']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.td_sequential(df['close']).add_prefix('td_sequential_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.td_sequential()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TD_UP']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("td_sequential", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """
    Test function for the td_sequential indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the td_sequential indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["td_sequential"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
