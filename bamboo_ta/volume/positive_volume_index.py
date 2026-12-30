"""Bamboo TA calculations for positive volume index."""

# -*- coding: utf-8 -*-
# positive_volume_index.py (refactored)
import pandas as pd
from bamboo_ta.utils import (
    calculate_ema,
    calculate_sma,
    verify_series,
    get_offset,
    finalize_dataframe,
)


def positive_volume_index(
    close: pd.Series,
    volume: pd.Series,
    signal_type: str = "EMA",
    signal_length: int = 255,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Positive Volume Index (PVI)."""
    if not isinstance(signal_length, int) or signal_length <= 0:
        raise ValueError("signal_length must be a positive integer")

    min_period = max(signal_length, 2)
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    offset = get_offset(offset)

    if close is None or volume is None:
        return None

    if not close.index.equals(volume.index):
        raise ValueError("close and volume must have identical indexes")

    returns = close.pct_change(fill_method=None)
    vol_up = volume > volume.shift(1)
    growth_factor = 1.0 + returns.where(vol_up, 0.0).fillna(0.0)
    pvi = 1000.0 * growth_factor.cumprod()

    if signal_type.upper() == "EMA":
        pvi_signal = calculate_ema(pvi, signal_length)
    elif signal_type.upper() == "SMA":
        pvi_signal = calculate_sma(pvi, signal_length)
    else:
        raise ValueError(f"Invalid signal_type: {signal_type}. Use 'EMA' or 'SMA'.")

    columns = {
        "pvi": pvi,
        "pvi_signal": pvi_signal,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


positive_volume_index.__doc__ = """
Name:
    Positive Volume Index (PVI)

Description:
    A cumulative, 1000-based index that changes only when volume is higher than
    on the previous bar. On a qualifying bar, the previous PVI is multiplied by
    ``1 + close.pct_change()``; otherwise it is carried forward unchanged. An
    EMA or SMA signal provides a smoothed comparison baseline.

Sources:
    Bamboo TA implementation in bamboo_ta.volume.positive_volume_index. See Description and
    More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(signal_length, 2)
    returns = close.pct_change(fill_method=None)
    vol_up = volume > volume.shift(1)
    growth_factor = 1.0 + returns.where(vol_up, 0.0).fillna(0.0)
    pvi = 1000.0 * growth_factor.cumprod()
    pvi_signal = calculate_ema(pvi, signal_length)
    pvi_signal = calculate_sma(pvi, signal_length)

Availability:
    Leading missing rows on the default reference input: 0
    (pvi, pvi_signal).

Interpretation:
    Read pvi alongside pvi_signal on the same row. The individual fields are described below.

Parameters:
    - close (pd.Series): Closing prices.
    - volume (pd.Series): Traded volume.
    - signal_type (str): ``EMA`` or ``SMA``. Default is ``EMA``.
    - signal_length (int): Signal smoothing length. Default is 255.
    - offset (int): Number of rows to shift all outputs. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive.
    - prefix (str): Optional prefix applied to every output column.

Returns:
    pd.DataFrame: Index-aligned columns ``pvi`` and ``pvi_signal`` (prefixed
    when requested).

Column meaning + practical usage:
    pvi:
        Calculation in local variables: 1000.0 * growth_factor.cumprod()
    pvi_signal:
        pvi signal (Positive Volume Index (PVI)). Access this field with result['pvi_signal'].

Examples:
    import bamboo_ta as bta

    # Method 1: Add both index-aligned outputs
    df[['pvi', 'pvi_signal']] = bta.positive_volume_index(
        df['close'], df['volume']
    )

    # Method 2: Access an individual output
    result = bta.positive_volume_index(
        df['close'], df['volume']
    )
    primary = result['pvi']
    print(primary.tail())

    # Method 3: Use the DataFrame accessor
    result = df.bta.positive_volume_index(signal_length=255)

    # Practical usage: compare the cumulative index with its signal
    bullish_volume_regime = result['pvi'] > result['pvi_signal']

    # Method 4: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("positive_volume_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Norman Fosback's conventional recursive, 1000-based Positive Volume Index.
"""


def test():
    """
    Test function for the positive_volume_index indicator.

    This function uses the generic test_indicator function from the bamboo_ta package
    to test the positive_volume_index indicator.

    Returns:
        None: Displays the results to the console
    """
    try:
        # Import the test_indicator function from bamboo_ta
        from bamboo_ta import test_indicator

        # Test the indicator
        test_indicator(globals()["positive_volume_index"])

    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


# Execute the test if this file is run directly
if __name__ == "__main__":
    test()
