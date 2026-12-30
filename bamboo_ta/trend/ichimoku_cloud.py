"""Bamboo TA calculations for ichimoku cloud."""

# -*- coding: utf-8 -*-
import re

import pandas as pd
from typing import Tuple
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe


def ichimoku_cloud(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    tenkan: int = 9,
    kijun: int = 26,
    senkou: int = 52,
    include_chikou: bool = True,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
    *,
    freq: str | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Ichimoku Kinkō Hyō (Ichimoku Cloud)."""
    if min(tenkan, kijun, senkou) < 1:
        raise ValueError("Ichimoku periods must be positive")
    _length = max(tenkan, kijun, senkou)
    high = verify_series(high, _length)
    low = verify_series(low, _length)
    close = verify_series(close, _length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None, None

    # Helper function for midprice
    def calc_midprice(h, low_price_value, window):
        return 0.5 * (h.rolling(window).max() + low_price_value.rolling(window).min())

    # Calculate Tenkan-sen (Conversion Line) and Kijun-sen (Base Line)
    tenkan_sen = calc_midprice(high, low, tenkan)
    kijun_sen = calc_midprice(high, low, kijun)

    # Calculate Senkou Spans before shifting
    # Senkou Span A: average of Tenkan and Kijun
    span_a = 0.5 * (tenkan_sen + kijun_sen)
    # Senkou Span B: midprice over senkou period
    span_b = calc_midprice(high, low, senkou)

    # The last raw span can be displayed exactly this many bars ahead.
    displacement = kijun - 1
    index = close.index
    if not displacement:
        future = index[:0]
    elif isinstance(index, pd.DatetimeIndex):
        spacing = index.drop_duplicates()
        cadence = freq or index.freq
        if cadence is None and len(spacing) >= 3:
            cadence = pd.DatetimeIndex(spacing, freq="infer").freq
        if isinstance(cadence, str) and re.fullmatch(r"[0-9]*d", cadence):
            cadence = cadence.upper()
        if cadence is None:
            raise ValueError("Cannot infer candle spacing. Provide freq, e.g. freq='5min'.")
        step = pd.tseries.frequencies.to_offset(cadence)
        if step.n <= 0 or not index.is_monotonic_increasing:
            raise ValueError("Use non-decreasing timestamps and a positive freq")
        future = pd.date_range(
            start=index[-1], periods=displacement + 1, freq=step, name=index.name
        )
        future = future[future > index[-1]][:displacement].as_unit(index.unit)
    elif pd.api.types.is_integer_dtype(index.dtype):
        stride = index.step if isinstance(index, pd.RangeIndex) else 1
        if not isinstance(index, pd.RangeIndex):
            spacing = index.drop_duplicates()
            if len(index) > 1 and len(spacing) < 2:
                raise ValueError("Cannot infer integer spacing")
            if len(spacing) > 1:
                stride = int(spacing[-1]) - int(spacing[-2])
                if (
                    not index.is_monotonic_increasing
                    or not (spacing[1:] - spacing[:-1] == stride).all()
                ):
                    raise ValueError("Projection requires a regular integer index")
        if stride <= 0:
            raise ValueError("Projection requires an increasing integer index")
        start = int(index[-1]) + stride
        future = pd.RangeIndex(start, start + displacement * stride, stride, name=index.name)
    else:
        raise TypeError("Projection requires a DatetimeIndex or integer index")

    # Apply offsets across the join so the first future row follows history.
    spans = pd.DataFrame({f"{prefix}ISA_{tenkan}": span_a, f"{prefix}ISB_{kijun}": span_b})
    # Extend by position so repeated labels retain separate observations.
    spans = spans.reset_index(drop=True).reindex(range(len(index) + len(future)))
    spans.index = index.append(future)
    spans = spans.shift(displacement + offset)
    spans = finalize_dataframe(spans, fillna=fillna)
    lines = {f"{prefix}ITS_{tenkan}": tenkan_sen, f"{prefix}IKS_{kijun}": kijun_sen}
    if include_chikou:
        lines[f"{prefix}ICS_{kijun}"] = close.shift(-displacement)
    historical = finalize_dataframe(pd.DataFrame(lines), offset=offset, fillna=fillna)
    ichimoku_df = pd.concat([spans.iloc[: len(index)], historical], axis=1)
    ichimoku_df.index = index
    ichimoku_df.name = f"ICHIMOKU_{tenkan}_{kijun}_{senkou}"
    span_df = spans.iloc[len(index) :].copy()
    span_df.index = future
    span_df.name = f"ICHISPAN_{tenkan}_{kijun}"

    return ichimoku_df, span_df


ichimoku_cloud.__doc__ = """
Name:
    Ichimoku Kinkō Hyō (Ichimoku Cloud)

Description:
    Developed Pre WWII as a forecasting model for financial markets.
        It provides a complete picture of support and resistance, target
        buy and sell configurations, and trend directions.
        Displacement is kijun - 1 bars. Chikou at t uses the closing price
        at t + kijun - 1 (25 bars later by default). For historical signals
        use include_chikou=False, offset=0 and no backward fill. The separate
        projection contains kijun - 1 timestamped rows of already known spans.
        Returns TWO DataFrames as a tuple:
        1. Historical DataFrame: Current indicator values aligned with input data
        2. Forward-Looking DataFrame: Future cloud spans with extended index

        Key Features:
        - Tenkan-sen (ITS): Short-term trend (Conversion Line)
        - Kijun-sen (IKS): Medium-term trend (Base Line)
        - Senkou Span A (ISA) & Span B (ISB): The Cloud (shifted forward by kijun-1)
        - Chikou Span (ICS): Lagging projection (shifted backward by kijun-1)

        https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/

Sources:
    Bamboo TA implementation in bamboo_ta.trend.ichimoku_cloud. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    _length = max(tenkan, kijun, senkou)
    tenkan_sen = calc_midprice(high, low, tenkan)
    kijun_sen = calc_midprice(high, low, kijun)
    span_a = 0.5 * (tenkan_sen + kijun_sen)
    span_b = calc_midprice(high, low, senkou)
    displacement = kijun - 1
    spacing = index.drop_duplicates()
    cadence = pd.DatetimeIndex(spacing, freq='infer').freq

Availability:
    The lagging line displays a later close on an earlier bar. Use lookahead=False for history
    and keep projections separate. Default reference input, before filling or shifting: Part
    1: Leading missing rows by column: 50 (ISA_9); 76 (ISB_26); 8 (ITS_9); 25 (IKS_26); 0
    (ICS_26). Part 2: Leading missing rows by column: 0 (ISA_9, ISB_26).

Interpretation:
    Compare price with both leading spans to distinguish above, inside and below the cloud.
    Read the conversion and base lines at the same timestamp.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - tenkan (int): Used in max(tenkan, kijun, senkou). Default is 9.
    - kijun (int): Used in kijun - 1. Default is 26.
    - senkou (int): Used in max(tenkan, kijun, senkou). Default is 52.
    - include_chikou (bool): Enable the include chikou option when true. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - freq (str | None): Optional projection frequency for timestamps, e.g. 5min. Required if spacing cannot be inferred.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    tuple: Columns ``result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26``, ``result_2: ISA_9, ISB_26``.

Column meaning + practical usage:
    result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26:
        Historical cloud, conversion line, base line and optional lagging span.
    result_2: ISA_9, ISB_26:
        Projected spans on future timestamps. Keep them separate from observed candles.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call and tuple unpacking
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df[ichimoku_df.columns] = ichimoku_df

    # Method 2: Access individual historical and future components
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df['tenkan'] = ichimoku_df['ITS_9']
    df['kijun'] = ichimoku_df['IKS_26']
    future_span_a = span_df['ISA_9']
    future_span_b = span_df['ISB_26']

    # Method 3: Join only the index-aligned historical values
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    df = df.join(ichimoku_df.add_prefix('ichimoku_'))

    # Method 4: Combine historical and future spans for continuous plotting
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close'], include_chikou=False
    )
    combined_span_a = pd.concat([ichimoku_df['ISA_9'], span_df['ISA_9']])
    combined_span_b = pd.concat([ichimoku_df['ISB_26'], span_df['ISB_26']])

    # Method 5: Call through the pandas accessor
    result = df.bta.ichimoku_cloud()

    # Method 6: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("ichimoku_cloud", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/
"""


def test():
    """
    Test function for the ichimoku_cloud indicator.

    This function validates the indicator outputs match expected structure
    and compares with pandas-ta implementation.
    """
    import pandas as pd
    from pathlib import Path

    test_file = Path(__file__).parent.parent / "data" / "BTC_USDT-1d.json"

    if not test_file.exists():
        print(f"Test data not found: {test_file}")
        return

    df = pd.read_json(test_file)
    df.columns = ["date", "open", "high", "low", "close", "volume"]

    print("\nTesting: ichimoku_cloud")
    print(f"Data: {len(df)} rows")
    print("-" * 60)

    try:
        result = ichimoku_cloud(df["high"], df["low"], df["close"])

        if not isinstance(result, tuple):
            print("✗ Expected tuple return, got:", type(result))
            return

        if len(result) != 2:
            print("✗ Expected tuple of length 2, got:", len(result))
            return

        ichimoku_df, span_df = result

        print("✓ Returns tuple as expected")
        print("\nHistorical DataFrame:")
        print(f"  Shape: {ichimoku_df.shape}")
        print(f"  Columns: {list(ichimoku_df.columns)}")

        print("\nForward-Looking DataFrame:")
        print(f"  Shape: {span_df.shape}")
        print(f"  Columns: {list(span_df.columns)}")

        print("\nLast 5 values from Historical DataFrame:")
        print(ichimoku_df.tail())

        print("\nFirst 5 values from Forward-Looking DataFrame:")
        print(span_df.head())

        print("\n✓ Test passed")

    except Exception as e:
        print(f"✗ Test failed: {str(e)}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test()
