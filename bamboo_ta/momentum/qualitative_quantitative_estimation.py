"""Bamboo TA calculations for qualitative quantitative estimation."""

# -*- coding: utf-8 -*-
# qualitative_quantitative_estimation.py
import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    verify_series,
    get_offset,
    finalize_dataframe,
)


def qqe_mod(
    close: pd.Series,
    rsi_period: int = 6,
    rsi_smoothing: int = 5,
    qqe_factor: float = 3.0,
    threshold: int = 3,
    bollinger_length: int = 50,
    bb_multiplier: float = 0.35,
    rsi_period2: int = 6,
    rsi_smoothing2: int = 5,
    qqe_factor2: float = 1.61,
    threshold2: int = 3,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Qualitative Quantitative Estimation (QQE) Mod."""

    def wilders(series: pd.Series, period: int) -> pd.Series:
        return series.ewm(alpha=1 / period, adjust=False).mean()

    def rsi(series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = wilders(gain, period)
        avg_loss = wilders(loss, period)
        rs = avg_gain / avg_loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def qqe_core(rs_index: pd.Series, smoothing: int, factor: float) -> tuple[pd.Series, pd.Series]:
        rs_smoothed = rs_index.ewm(span=smoothing, adjust=False).mean()
        delta = (rs_smoothed - rs_smoothed.shift()).abs()
        period = smoothing * 2 - 1
        dar = wilders(wilders(delta, period), period) * factor

        rs_vals = rs_smoothed.to_numpy(float)
        dar_vals = dar.fillna(0.0).to_numpy(float)

        n = len(rs_vals)
        longband = rs_vals - dar_vals
        shortband = rs_vals + dar_vals
        trend = np.zeros(n)

        for i in range(1, n):
            prev_long = longband[i - 1]
            prev_short = shortband[i - 1]
            previous = rs_vals[i - 1]
            current = rs_vals[i]
            if previous > prev_long and current > prev_long:
                longband[i] = max(prev_long, longband[i])
            if previous < prev_short and current < prev_short:
                shortband[i] = min(prev_short, shortband[i])

            if rs_vals[i] > prev_short:
                trend[i] = 1
            elif rs_vals[i] < prev_long:
                trend[i] = 0
            else:
                trend[i] = trend[i - 1]

        tl = np.where(trend == 1, longband, shortband) - 50
        hist = rs_smoothed - 50
        return pd.Series(hist, index=rs_index.index), pd.Series(tl, index=rs_index.index)

    close = verify_series(close, max(rsi_period, rsi_period2) + max(rsi_smoothing, rsi_smoothing2))
    offset = get_offset(offset)

    if close is None:
        return None

    hist1, tl1 = qqe_core(rsi(close, rsi_period), rsi_smoothing, qqe_factor)
    basis = tl1.rolling(window=bollinger_length).mean()
    dev = bb_multiplier * tl1.rolling(window=bollinger_length).std(ddof=0)
    upper = basis + dev
    lower = basis - dev

    if (rsi_period, rsi_smoothing, qqe_factor) == (rsi_period2, rsi_smoothing2, qqe_factor2):
        hist2, tl2 = hist1, tl1
    else:
        hist2, tl2 = qqe_core(rsi(close, rsi_period2), rsi_smoothing2, qqe_factor2)

    qqe_up = hist2.where((hist1 > upper) & (hist2 > upper))
    qqe_down = hist2.where((hist1 < lower) & (hist2 < lower))

    result = pd.DataFrame(
        {
            "qqe_line": tl2,
            "hist": hist2,
            "qqe_up": qqe_up,
            "qqe_down": qqe_down,
        }
    )

    if prefix:
        result = result.rename(columns={col: f"{prefix}_{col}" for col in result.columns})

    return finalize_dataframe(result, offset=offset, fillna=fillna)


qqe_mod.__doc__ = """
Name:
    Qualitative Quantitative Estimation (QQE) Mod

Description:
    Dual QQE calculation with a Bollinger overlay used to highlight
        momentum surges above/below the threshold channels.

Sources:
    Bamboo TA implementation in bamboo_ta.momentum.qualitative_quantitative_estimation. See
    Description and More info for background and references.

Formula:
    Selected expressions from the implementation (branches depend on settings):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = wilders(gain, period)
    avg_loss = wilders(loss, period)
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rs_smoothed = rs_index.ewm(span=smoothing, adjust=False).mean()
    delta = (rs_smoothed - rs_smoothed.shift()).abs()

Availability:
    Leading missing rows on the default reference input: 9
    (qqe_line, hist); 61 (qqe_up); 58 (qqe_down).

Interpretation:
    Read qqe_line alongside hist on the same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - rsi_period (int): RSI window in bars. Default is 6.
    - rsi_smoothing (int): Used in max(rsi_smoothing, rsi_smoothing2). Default is 5.
    - qqe_factor (float): Used in qqe_core(rsi(close, rsi_period), rsi_smoothing, qqe_factor). Default is 3.0.
    - threshold (int): Boundary for the condition. Default is 3.
    - bollinger_length (int): BOLLINGER window in bars. Default is 50.
    - bb_multiplier (float): Used in bb_multiplier * tl1.rolling(window=bollinger_length).std(ddof=0). Default is 0.35.
    - rsi_period2 (int): Used in rsi(close, rsi_period2). Default is 6.
    - rsi_smoothing2 (int): Used in max(rsi_smoothing, rsi_smoothing2). Default is 5.
    - qqe_factor2 (float): Used in qqe_core(rsi(close, rsi_period2), rsi_smoothing2, qqe_factor2). Default is 1.61.
    - threshold2 (int): Second decision boundary. Default is 3.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``qqe_line``, ``hist``, ``qqe_up``, ``qqe_down``.

Column meaning + practical usage:
    qqe_line:
        qqe line (Qualitative Quantitative Estimation (QQE) Mod). Access this field with
        result['qqe_line'].
    hist:
        Difference between the main line and its signal. Zero indicates agreement.
    qqe_up:
        Calculation in local variables: hist2.where((hist1 > upper) & (hist2 > upper))
    qqe_down:
        Calculation in local variables: hist2.where((hist1 < lower) & (hist2 < lower))

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['qqe_line', 'hist', 'qqe_up', 'qqe_down']
    df[columns] = bta.qqe_mod(df['close'])

    # Method 2: Named result and individual column access
    result = bta.qqe_mod(df['close'])
    df['custom_qqe_line'] = result['qqe_line']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.qqe_mod(df['close']).add_prefix('qqe_mod_')
    df = df.join(result)

    # Method 4: DataFrame accessor
    accessor_result = df.bta.qqe_mod()
    df = df.join(accessor_result.add_prefix('accessor_'))

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'qqe_line']].dropna()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("qqe_mod", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    Repository-specific implementation; see this module for calculation details.
"""


def test():
    """Run QQE Mod through the shared indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["qqe_mod"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
