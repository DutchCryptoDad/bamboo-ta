"""Bamboo TA calculations for wave trend."""

# -*- coding: utf-8 -*-
# wave_trend.py (refactored)

import pandas as pd
from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def wave_trend(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    chlen: int = 10,
    avg: int = 21,
    smalen: int = 4,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Wave Trend."""
    min_period = max(chlen, avg, smalen) + 1
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    offset = get_offset(offset)

    if high is None or low is None or close is None:
        return None

    hlc3 = (high + low + close) / 3
    esa = hlc3.ewm(span=chlen, adjust=False).mean()
    abs_diff = (hlc3 - esa).abs()
    d = abs_diff.ewm(span=chlen, adjust=False).mean()
    ci = (hlc3 - esa) / (0.015 * d)
    tci = ci.ewm(span=avg, adjust=False).mean()
    wt1 = tci
    wt2 = wt1.rolling(window=smalen).mean()

    columns = {
        "wt1": wt1,
        "wt2": wt2,
    }

    if prefix:
        columns = {f"{prefix}_{name}": series for name, series in columns.items()}

    result = finalize_dataframe(
        pd.DataFrame(columns),
        offset=offset,
        fillna=fillna,
    )

    return result


wave_trend.__doc__ = """
Name:
    Wave Trend

Description:
    WaveTrend

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.wave_trend. See Description and More info
    for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    min_period = max(chlen, avg, smalen) + 1
    hlc3 = (high + low + close) / 3
    esa = hlc3.ewm(span=chlen, adjust=False).mean()
    abs_diff = (hlc3 - esa).abs()
    d = abs_diff.ewm(span=chlen, adjust=False).mean()
    ci = (hlc3 - esa) / (0.015 * d)
    tci = ci.ewm(span=avg, adjust=False).mean()
    wt2 = wt1.rolling(window=smalen).mean()

Availability:
    Leading missing rows on the default reference input: 1
    (wt1); 4 (wt2).

Interpretation:
    Read wt1 alongside wt2 on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - chlen (int): Used in max(chlen, avg, smalen). Default is 10.
    - avg (int): Used in max(chlen, avg, smalen). Default is 21.
    - smalen (int): Used in max(chlen, avg, smalen). Default is 4.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``wt1``, ``wt2``.

Column meaning + practical usage:
    wt1:
        wt1 (Wave Trend). Access this field with result['wt1'].
    wt2:
        Calculation in local variables: wt1.rolling(window=smalen).mean()

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['wt1', 'wt2']
    df[columns] = bta.wave_trend(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.wave_trend(df['high'], df['low'], df['close'])
    df['custom_wt1'] = result['wt1']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.wave_trend(df['high'], df['low'], df['close']).add_prefix('wave_trend_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'wt1']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.wave_trend()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("wave_trend", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the wave_trend indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["wave_trend"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
