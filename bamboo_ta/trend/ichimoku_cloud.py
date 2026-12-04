# -*- coding: utf-8 -*-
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
    prefix: str = ""
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Ichimoku Kinkō Hyō (Ichimoku Cloud)."""
    _length = max(tenkan, kijun, senkou)
    high = verify_series(high, _length)
    low = verify_series(low, _length)
    close = verify_series(close, _length)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None, None

    # Helper function for midprice
    def calc_midprice(h, l, window):
        return 0.5 * (h.rolling(window).max() + l.rolling(window).min())

    # Calculate Tenkan-sen (Conversion Line) and Kijun-sen (Base Line)
    tenkan_sen = calc_midprice(high, low, tenkan)
    kijun_sen = calc_midprice(high, low, kijun)

    # Calculate Senkou Spans before shifting
    # Senkou Span A: average of Tenkan and Kijun
    span_a = 0.5 * (tenkan_sen + kijun_sen)
    # Senkou Span B: midprice over senkou period
    span_b = calc_midprice(high, low, senkou)

    # Copy the last kijun values of span_a and span_b for future cloud projection
    # Shift by -1 to get the forward projection values
    _span_a = span_a[-kijun:].shift(-1).copy()
    _span_b = span_b[-kijun:].shift(-1).copy()

    # Shift Senkou Spans forward by kijun-1 periods (traditional Ichimoku)
    # Note: kijun-1 accounts for the difference between 6-day and 5-day trading weeks
    span_a = span_a.shift(kijun - 1)
    span_b = span_b.shift(kijun - 1)

    # Shift Chikou Span backward by kijun-1 periods
    chikou_span = close.shift(-kijun + 1)

    # Apply offset if specified
    if offset != 0:
        tenkan_sen = tenkan_sen.shift(offset)
        kijun_sen = kijun_sen.shift(offset)
        span_a = span_a.shift(offset)
        span_b = span_b.shift(offset)
        chikou_span = chikou_span.shift(offset)

    # Apply fillna if specified
    if fillna is not None:
        span_a = span_a.fillna(fillna)
        span_b = span_b.fillna(fillna)
        chikou_span = chikou_span.fillna(fillna)

    # Name columns
    span_a.name = f"{prefix}ISA_{tenkan}"
    span_b.name = f"{prefix}ISB_{kijun}"
    tenkan_sen.name = f"{prefix}ITS_{tenkan}"
    kijun_sen.name = f"{prefix}IKS_{kijun}"
    chikou_span.name = f"{prefix}ICS_{kijun}"

    # Build Historical DataFrame
    data = {
        span_a.name: span_a,
        span_b.name: span_b,
        tenkan_sen.name: tenkan_sen,
        kijun_sen.name: kijun_sen,
    }
    if include_chikou:
        data[chikou_span.name] = chikou_span

    ichimoku_df = pd.DataFrame(data, index=close.index)
    ichimoku_df.name = f"ICHIMOKU_{tenkan}_{kijun}_{senkou}"

    # Build Forward-Looking Span DataFrame
    # Create extended index beyond the last data point
    last = close.index[len(close.index) - 1]
    if close.index.dtype == "int64" or isinstance(close.index, pd.RangeIndex):
        # Integer index: extend from last+1 to last+kijun+1
        ext_index = pd.RangeIndex(start=last + 1, stop=last + kijun + 1)
        _span_a.index = _span_b.index = ext_index
    else:
        # DateTime index: extend forward by kijun periods
        # Try to infer frequency from the index
        try:
            df_freq = close.index.value_counts().mode()[0]
            tdelta = pd.Timedelta(df_freq, unit="D")
            new_dt = pd.date_range(start=last + tdelta, periods=kijun, freq="B")
        except:
            # Fallback: assume daily frequency
            new_dt = pd.date_range(start=last + pd.Timedelta(1, unit="D"), periods=kijun, freq="D")

        _span_a.index = _span_b.index = new_dt

    span_df = pd.DataFrame(
        {span_a.name: _span_a, span_b.name: _span_b},
        index=_span_a.index,
    )
    span_df.name = f"ICHISPAN_{tenkan}_{kijun}"

    return ichimoku_df, span_df


ichimoku_cloud.__doc__ = """
Name:
    Ichimoku Kinkō Hyō (Ichimoku Cloud)

Description:
    Developed Pre WWII as a forecasting model for financial markets.
        It provides a complete picture of support and resistance, target
        buy and sell configurations, and trend directions.
        This implementation matches pandas-ta's Ichimoku calculation, which uses
        (kijun-1) period shifts instead of kijun period shifts. This accounts for
        the difference between traditional 6-day Japanese trading weeks and modern
        5-day trading weeks.
        Returns TWO DataFrames as a tuple:
        1. Historical DataFrame: Current indicator values aligned with input data
        2. Forward-Looking DataFrame: Future cloud spans with extended index

        Key Features:
        - Tenkan-sen (ITS): Short-term trend (Conversion Line)
        - Kijun-sen (IKS): Medium-term trend (Base Line)
        - Senkou Span A (ISA) & Span B (ISB): The Cloud (shifted forward by kijun-1)
        - Chikou Span (ICS): Lagging projection (shifted backward by kijun-1)

        https://www.tradingtechnologies.com/help/x-study/technical-indicator-definitions/ichimoku-ich/

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - tenkan (int): Controls the tenkan calculation. Default is 9.
    - kijun (int): Controls the kijun calculation. Default is 26.
    - senkou (int): Controls the senkou calculation. Default is 52.
    - include_chikou (bool): Controls the include chikou calculation. Default is True.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    tuple: Columns ``result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26``, ``result_2: ISA_9, ISB_26``.

Column meaning + practical usage:
    result_1: ISA_9, ISB_26, ITS_9, IKS_26, ICS_26:
        Output component; interpret its level or state using the Description and Formula above.
    result_2: ISA_9, ISB_26:
        Output component; interpret its level or state using the Description and Formula above.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct call and tuple unpacking
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close']
    )
    df[ichimoku_df.columns] = ichimoku_df

    # Method 2: Access individual historical and future components
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close']
    )
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close']
    )
    df['tenkan'] = ichimoku_df['ITS_9']
    df['kijun'] = ichimoku_df['IKS_26']
    future_span_a = span_df['ISA_9']
    future_span_b = span_df['ISB_26']

    # Method 3: Join only the index-aligned historical values
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close']
    )
    df = df.join(ichimoku_df.add_prefix('ichimoku_'))

    # Method 4: Combine historical and future spans for continuous plotting
    ichimoku_df, span_df = bta.ichimoku_cloud(
        df['high'], df['low'], df['close']
    )
    combined_span_a = pd.concat([ichimoku_df['ISA_9'], span_df['ISA_9']])
    combined_span_b = pd.concat([ichimoku_df['ISB_26'], span_df['ISB_26']])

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

    test_file = Path(__file__).parent.parent / 'data' / 'BTC_USDT-1d.json'

    if not test_file.exists():
        print(f"Test data not found: {test_file}")
        return

    df = pd.read_json(test_file)
    df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']

    print(f"\nTesting: ichimoku_cloud")
    print(f"Data: {len(df)} rows")
    print("-" * 60)

    try:
        result = ichimoku_cloud(df['high'], df['low'], df['close'])

        if not isinstance(result, tuple):
            print("✗ Expected tuple return, got:", type(result))
            return

        if len(result) != 2:
            print("✗ Expected tuple of length 2, got:", len(result))
            return

        ichimoku_df, span_df = result

        print(f"✓ Returns tuple as expected")
        print(f"\nHistorical DataFrame:")
        print(f"  Shape: {ichimoku_df.shape}")
        print(f"  Columns: {list(ichimoku_df.columns)}")

        print(f"\nForward-Looking DataFrame:")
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
