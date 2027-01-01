"""Bamboo TA calculations for trix histogram."""

# -*- coding: utf-8 -*-
import pandas as pd
from bamboo_ta.utils import get_offset, verify_series, finalize_dataframe
from bamboo_ta.momentum.triple_exponential_average import triple_exponential_average


def trix_histogram(
    close: pd.Series,
    length: int = 18,
    signal: int = 9,
    scalar: float = 100.0,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """TRIX Histogram (TRIXH)."""
    length = int(length) if length and length > 0 else 18
    signal = int(signal) if signal and signal > 0 else 9
    scalar = float(scalar) if scalar else 100.0
    close = verify_series(close, length)
    offset = get_offset(offset)

    if close is None:
        return None

    trix_df = triple_exponential_average(
        close, length=length, signal=signal, scalar=scalar, drift=1, offset=0
    )

    if trix_df is None:
        return None

    cols = list(trix_df.columns)
    trix_line = trix_df[cols[0]]
    trix_signal = trix_df[cols[1]]

    histogram = trix_line - trix_signal

    _props = f"_{length}_{signal}"
    trix_line.name = f"{prefix}TRIX{_props}"
    trix_signal.name = f"{prefix}TRIX_Signal{_props}"
    histogram.name = f"{prefix}TRIX_Histogram{_props}"

    data = {
        trix_line.name: trix_line,
        trix_signal.name: trix_signal,
        histogram.name: histogram,
    }
    df = pd.DataFrame(data)

    return finalize_dataframe(df, offset=offset, fillna=fillna)


trix_histogram.__doc__ = """
Name:
    TRIX Histogram (TRIXH)

Description:
    TRIX Histogram extends the TRIX indicator by adding a signal line and
            histogram. The histogram represents the difference between TRIX and
            its signal line, similar to MACD histogram, helping identify momentum
            changes and divergences.

            https://www.investopedia.com/terms/t/trix.asp

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.trix_histogram. See Description and More
    info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    signal = int(signal) if signal and signal > 0 else 9
    scalar = float(scalar) if scalar else 100.0
    trix_df = triple_exponential_average(close, length=length, signal=signal, scalar=scalar, drift=1, offset=0)
    cols = list(trix_df.columns)
    histogram = trix_line - trix_signal

Availability:
    Leading missing rows on the default reference input: 1
    (TRIX_18_9); 9 (TRIX_Signal_18_9, TRIX_Histogram_18_9).

Interpretation:
    Read TRIX_18_9 alongside TRIX_Signal_18_9 on the same row. The individual fields are
    described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 18.
    - signal (int): Signal smoothing window in bars. Default is 9.
    - scalar (float): Scale factor applied to the calculation. Default is 100.0.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``TRIX_18_9``, ``TRIX_Signal_18_9``, ``TRIX_Histogram_18_9``.

Column meaning + practical usage:
    TRIX_18_9:
        TRIX (TRIX Histogram (TRIXH)). Access this field with result['TRIX_18_9'].
    TRIX_Signal_18_9:
        TRIX Signal (TRIX Histogram (TRIXH)). Access this field with result['TRIX_Signal_18_9'].
    TRIX_Histogram_18_9:
        TRIX Histogram (TRIX Histogram (TRIXH)). Access this field with
        result['TRIX_Histogram_18_9'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['TRIX_18_9', 'TRIX_Signal_18_9', 'TRIX_Histogram_18_9']
    df[columns] = bta.trix_histogram(df['close'])

    # Method 2: Named result and individual column access
    result = bta.trix_histogram(df['close'])
    df['custom_TRIX_18_9'] = result['TRIX_18_9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.trix_histogram(df['close']).add_prefix('trix_histogram_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.trix_histogram()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'TRIX_18_9']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("trix_histogram", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    https://www.investopedia.com/terms/t/trix.asp
"""


def test():
    """
    Test function for the trix_histogram indicator.
    """
    from bamboo_ta import test_indicator

    test_indicator(globals()["trix_histogram"])


if __name__ == "__main__":
    test()
