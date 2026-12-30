"""Bamboo TA calculations for pmax."""

# -*- coding: utf-8 -*-
# pmax.py
import numpy as np
import pandas as pd
from bamboo_ta.utils import (
    finalize_dataframe,
    get_offset,
    verify_series,
)


def pmax(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    *,
    open_series: pd.Series | None = None,
    period: int = 10,
    multiplier: float = 1.5,
    length: int = 20,
    ma_type: str = "EMA",
    src: str = "close",
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Pmax Indicator."""
    period = max(int(period), 1)
    length = max(int(length), 1)
    multiplier = float(multiplier)
    ma_type = (ma_type or "EMA").upper()
    src = (src or "close").lower()
    offset = get_offset(offset)

    high = verify_series(high, max(period, length))
    low = verify_series(low, max(period, length))
    close = verify_series(close, max(period, length))
    if high is None or low is None or close is None:
        return None

    if src == "close":
        masrc = close
    elif src == "hl2":
        masrc = (high + low) / 2
    elif src == "ohlc4":
        if open_series is None:
            raise ValueError("open_series is required for src='ohlc4'")
        open_series = verify_series(open_series, max(period, length))
        if open_series is None:
            return None
        masrc = (open_series + high + low + close) / 4
    else:
        raise ValueError(f"Invalid src value: {src}")

    if ma_type == "EMA":
        mavalue = masrc.ewm(span=length, adjust=False).mean()
    elif ma_type == "SMA":
        mavalue = masrc.rolling(window=length).mean()
    else:
        raise ValueError(f"Invalid ma_type value: {ma_type}")

    tr = np.maximum(
        high - low,
        np.maximum((high - close.shift()).abs(), (low - close.shift()).abs()),
    )
    atr = tr.rolling(window=period).mean()

    basic_ub = mavalue + (multiplier * atr)
    basic_lb = mavalue - (multiplier * atr)

    final_ub = np.zeros(len(close))
    final_lb = np.zeros(len(close))

    basic_ub_values = basic_ub.to_numpy()
    mavalue_values = mavalue.to_numpy()
    basic_lb_values = basic_lb.to_numpy()
    for i in range(period, len(close)):
        prev_ub = final_ub[i - 1]
        prev_lb = final_lb[i - 1]
        final_ub[i] = (
            basic_ub_values[i]
            if basic_ub_values[i] < prev_ub or mavalue_values[i - 1] > prev_ub
            else prev_ub
        )
        final_lb[i] = (
            basic_lb_values[i]
            if basic_lb_values[i] > prev_lb or mavalue_values[i - 1] < prev_lb
            else prev_lb
        )

    pm_arr = np.zeros(len(close))
    mavalue_values = mavalue.to_numpy()
    for i in range(period, len(close)):
        prev_pm = pm_arr[i - 1]
        if prev_pm == final_ub[i - 1] and mavalue_values[i] <= final_ub[i]:
            pm_arr[i] = final_ub[i]
        elif prev_pm == final_ub[i - 1] and mavalue_values[i] > final_ub[i]:
            pm_arr[i] = final_lb[i]
        elif prev_pm == final_lb[i - 1] and mavalue_values[i] >= final_lb[i]:
            pm_arr[i] = final_lb[i]
        elif prev_pm == final_lb[i - 1] and mavalue_values[i] < final_lb[i]:
            pm_arr[i] = final_ub[i]
        else:
            pm_arr[i] = 0.0

    pmax_trend = pd.Series(index=close.index, dtype=object)
    pmax_trend_values = pmax_trend.to_numpy(copy=True)
    for i in range(len(close)):
        if pm_arr[i] > 0.0:
            pmax_trend_values[i] = "down" if mavalue_values[i] < pm_arr[i] else "up"
        else:
            pmax_trend_values[i] = np.nan
    pmax_trend.iloc[:] = pmax_trend_values

    result = pd.DataFrame(
        {
            "pmax": pm_arr,
            "pmax_trend": pmax_trend,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    string_cols = [col for col in result.columns if result[col].dtype == object]
    result = finalize_dataframe(
        result,
        offset=offset,
        fillna=fillna,
        string_columns=string_cols,
    )
    return result


pmax.__doc__ = """
Name:
    Pmax Indicator

Description:
    ATR-band moving average filter producing a directional line and trend labels.

Sources:
    Bamboo TA implementation in bamboo_ta.trend.pmax. See Description and More info for
    background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    multiplier = float(multiplier)
    ma_type = (ma_type or 'EMA').upper()
    src = (src or 'close').lower()
    masrc = (high + low) / 2
    masrc = (open_series + high + low + close) / 4
    mavalue = masrc.ewm(span=length, adjust=False).mean()
    mavalue = masrc.rolling(window=length).mean()
    tr = np.maximum(high - low, np.maximum((high - close.shift()).abs(), (low - close.shift()).abs()))

Availability:
    Leading missing rows on the default reference input: 0
    (pmax); 10 (pmax_trend).

Interpretation:
    Read pmax alongside pmax_trend on the same row. The individual fields are described below.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - open_series (pandas.Series | None): Opening prices indexed by candle. Default is None.
    - period (int): Primary lookback period. Default is 10.
    - multiplier (float): Scale factor for the calculated distance. Default is 1.5.
    - length (int): Primary lookback length. Default is 20.
    - ma_type (str): Type of moving average used for smoothing. Default is 'EMA'.
    - src (str): Used in src == 'hl2'. Default is 'close'.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``pmax``, ``pmax_trend``.

Column meaning + practical usage:
    pmax:
        pmax (Pmax Indicator). Access this field with result['pmax'].
    pmax_trend:
        Down when the moving average is below positive PMax, up otherwise. Missing until valid.

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['pmax', 'pmax_trend']
    df[columns] = bta.pmax(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.pmax(df['high'], df['low'], df['close'])
    df['custom_pmax'] = result['pmax']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.pmax(df['high'], df['low'], df['close']).add_prefix('pmax_')
    df = df.join(result)

    # Practical usage: inspect the distribution of pmax_trend states
    state_counts = df['pmax_trend'].value_counts(dropna=False)

    # Method 4: Call through the pandas accessor
    result = df.bta.pmax()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("pmax", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Test function for the pmax indicator."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["pmax"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as e:
        print(f"Error during testing: {e}")


if __name__ == "__main__":
    test()
