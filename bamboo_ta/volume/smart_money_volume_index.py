"""Bamboo TA calculations for smart money volume index."""

# -*- coding: utf-8 -*-
# smart_money_volume_index.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import (
    calculate_rma,
    crossover,
    crossunder,
    finalize_dataframe,
    get_offset,
    verify_series,
)


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _calc_pvi(close: pd.Series, volume: pd.Series) -> pd.Series:
    n = len(close)
    pvi_vals = np.full(n, np.nan, dtype=float)
    pvi = 1.0
    pvi_vals[0] = pvi
    close_values = close.to_numpy()
    volume_values = volume.to_numpy()
    for i in range(1, n):
        c = float(close_values[i])
        cp = float(close_values[i - 1])
        v = float(volume_values[i])
        vp = float(volume_values[i - 1])
        if c == 0.0 or cp == 0.0:
            pvi = pvi
        elif v > vp:
            pvi = pvi + ((c - cp) / cp) * pvi
        pvi_vals[i] = pvi
    return pd.Series(pvi_vals, index=close.index, dtype=float)


def _calc_nvi(close: pd.Series, volume: pd.Series) -> pd.Series:
    n = len(close)
    nvi_vals = np.full(n, np.nan, dtype=float)
    nvi = 1.0
    nvi_vals[0] = nvi
    close_values = close.to_numpy()
    volume_values = volume.to_numpy()
    for i in range(1, n):
        c = float(close_values[i])
        cp = float(close_values[i - 1])
        v = float(volume_values[i])
        vp = float(volume_values[i - 1])
        if c == 0.0 or cp == 0.0:
            nvi = nvi
        elif v < vp:
            nvi = nvi + ((c - cp) / cp) * nvi
        nvi_vals[i] = nvi
    return pd.Series(nvi_vals, index=close.index, dtype=float)


def _rsi_rma(series: pd.Series, length: int) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = calculate_rma(gain, length)
    avg_loss = calculate_rma(loss, length)
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _sum_last_n_non_na(series: pd.Series, length: int) -> pd.Series:
    values = series.to_numpy(dtype=float)
    out = np.full(len(series), np.nan, dtype=float)
    window: list[float] = []
    running = 0.0

    for i, v in enumerate(values):
        if not np.isnan(v):
            window.append(v)
            running += v
            if len(window) > length:
                running -= window.pop(0)
        if len(window) == length:
            out[i] = running

    return pd.Series(out, index=series.index, dtype=float)


def smart_money_volume_index(
    close: pd.Series,
    volume: pd.Series,
    mode: str = "Net",
    index_period: int = 25,
    flow_period: int = 14,
    normalization_period: int = 500,
    high_interest_threshold: float = 0.9,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Smart Money Volume Index [AlgoAlpha]."""
    mode = mode.strip().title()
    if mode not in {"Compare", "Net"}:
        raise ValueError("mode must be 'Compare' or 'Net'")

    index_period = max(int(index_period), 1)
    flow_period = max(int(flow_period), 1)
    normalization_period = max(int(normalization_period), 1)
    high_interest_threshold = min(max(float(high_interest_threshold), 0.01), 0.99)
    offset = get_offset(offset)

    min_period = max(index_period, flow_period, normalization_period, 255) + 2
    close = verify_series(close, min_period)
    volume = verify_series(volume, min_period)
    if close is None or volume is None:
        return None

    pvi = _calc_pvi(close, volume)
    nvi = _calc_nvi(close, volume)

    dumb = pvi - pvi.ewm(span=255, adjust=False).mean()
    smart = nvi - nvi.ewm(span=255, adjust=False).mean()

    drsi = _rsi_rma(dumb, flow_period)
    srsi = _rsi_rma(smart, flow_period)

    r_buy = srsi / drsi.replace(0.0, np.nan)
    r_sell = (100.0 - srsi) / (100.0 - drsi).replace(0.0, np.nan)

    sums_buy = _sum_last_n_non_na(r_buy, index_period)
    sums_sell = _sum_last_n_non_na(r_sell, index_period)

    peak = (
        pd.concat([sums_buy, sums_sell], axis=1)
        .max(axis=1)
        .rolling(window=normalization_period)
        .max()
    )
    index_buy = sums_buy / peak.replace(0.0, np.nan)
    index_sell = sums_sell / peak.replace(0.0, np.nan)
    net_index = index_buy - index_sell

    if mode == "Compare":
        sig_buy = index_buy
        sig_sell = index_sell
    else:
        sig_buy = net_index
        sig_sell = -net_index

    high_buy = (sig_buy > high_interest_threshold).astype(int)
    high_sell = (sig_sell > high_interest_threshold).astype(int)

    buy_cross_up = crossover(sig_buy, pd.Series(high_interest_threshold, index=close.index)).astype(
        int
    )
    sell_cross_up = crossover(
        sig_sell, pd.Series(high_interest_threshold, index=close.index)
    ).astype(int)
    buy_cross_down = crossunder(
        sig_buy, pd.Series(high_interest_threshold, index=close.index)
    ).astype(int)
    sell_cross_down = crossunder(
        sig_sell, pd.Series(high_interest_threshold, index=close.index)
    ).astype(int)

    suffix = f"{mode.lower()}_{index_period}_{flow_period}_{normalization_period}_{_fmt(high_interest_threshold)}"
    result = pd.DataFrame(
        {
            f"smvi_buy_index_{suffix}": index_buy,
            f"smvi_sell_index_{suffix}": index_sell,
            f"smvi_net_index_{suffix}": net_index,
            f"smvi_signal_buy_{suffix}": sig_buy,
            f"smvi_signal_sell_{suffix}": sig_sell,
            f"smvi_high_buy_{suffix}": high_buy,
            f"smvi_high_sell_{suffix}": high_sell,
            f"smvi_high_buy_cross_up_{suffix}": buy_cross_up,
            f"smvi_high_sell_cross_up_{suffix}": sell_cross_up,
            f"smvi_high_buy_cross_down_{suffix}": buy_cross_down,
            f"smvi_high_sell_cross_down_{suffix}": sell_cross_down,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


smart_money_volume_index.__doc__ = """
Name:
    Smart Money Volume Index [AlgoAlpha]

Description:
    Pine Script conversion of "Smart Money Volume Index [AlgoAlpha]".
        It compares normalized smart-vs-dumb money pressure using NVI/PVI-derived RSI flows,
        then builds buy/sell interest indices and a net interest oscillator.

        Key Features:
        - NVI and PVI baseline separation with EMA(255)
        - RSI-based flow ratios for buy/sell pressure
        - Rolling summation and peak normalization
        - Compare mode (separate buy/sell) and Net mode (single net oscillator)
        - High-interest threshold states and cross signals

        Based on TradingView script:
        "Smart Money Volume Index [AlgoAlpha]"

Formula:
    - dumb = PVI - EMA(PVI, 255)
        - smart = NVI - EMA(NVI, 255)
        - drsi = RSI(dumb, flow_period), srsi = RSI(smart, flow_period)
        - r_buy = srsi / drsi
        - r_sell = (100 - srsi) / (100 - drsi)
        - sums_buy = SUM(r_buy, index_period), sums_sell = SUM(r_sell, index_period)
        - peak = HIGHEST(max(sums_buy, sums_sell), normalization_period)
        - index_buy = sums_buy / peak, index_sell = sums_sell / peak
        - net_index = index_buy - index_sell

Sources:
    Bamboo TA implementation in bamboo_ta.volume.smart_money_volume_index. See Description and
    More info for background and references.

Availability:
    Leading missing rows on the default reference input: 560
    (smvi_buy_index_net_25_14_500_0.9, smvi_sell_index_net_25_14_500_0.9,
    smvi_net_index_net_25_14_500_0.9, smvi_signal_buy_net_25_14_500_0.9,
    smvi_signal_sell_net_25_14_500_0.9); 0 (smvi_high_buy_net_25_14_500_0.9,
    smvi_high_sell_net_25_14_500_0.9, smvi_high_buy_cross_up_net_25_14_500_0.9,
    smvi_high_sell_cross_up_net_25_14_500_0.9, smvi_high_buy_cross_down_net_25_14_500_0.9,
    smvi_high_sell_cross_down_net_25_14_500_0.9).

Interpretation:
    Read smvi_buy_index_net_25_14_500_0.9 alongside smvi_sell_index_net_25_14_500_0.9 on the
    same row. The individual fields are described below.

Parameters:
    - close (pandas.Series): Closing prices.
    - volume (pandas.Series): Traded volume.
    - mode (str): Used in mode.strip(). Default is 'Net'.
    - index_period (int): INDEX window in bars. Default is 25.
    - flow_period (int): FLOW window in bars. Default is 14.
    - normalization_period (int): NORMALIZATION window in bars. Default is 500.
    - high_interest_threshold (float): Used in _fmt(high_interest_threshold). Default is 0.9.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``smvi_buy_index_net_25_14_500_0.9``, ``smvi_sell_index_net_25_14_500_0.9``, ``smvi_net_index_net_25_14_500_0.9``, ``smvi_signal_buy_net_25_14_500_0.9``, ``smvi_signal_sell_net_25_14_500_0.9``, ``smvi_high_buy_net_25_14_500_0.9``, ``smvi_high_sell_net_25_14_500_0.9``, ``smvi_high_buy_cross_up_net_25_14_500_0.9``, ``smvi_high_sell_cross_up_net_25_14_500_0.9``, ``smvi_high_buy_cross_down_net_25_14_500_0.9``, ``smvi_high_sell_cross_down_net_25_14_500_0.9``.

Column meaning + practical usage:
    smvi_buy_index_net_25_14_500_0.9:
        smvi buy index net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_buy_index_net_25_14_500_0.9'].
    smvi_sell_index_net_25_14_500_0.9:
        smvi sell index net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_sell_index_net_25_14_500_0.9'].
    smvi_net_index_net_25_14_500_0.9:
        smvi net index net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_net_index_net_25_14_500_0.9'].
    smvi_signal_buy_net_25_14_500_0.9:
        smvi signal buy net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_signal_buy_net_25_14_500_0.9'].
    smvi_signal_sell_net_25_14_500_0.9:
        smvi signal sell net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_signal_sell_net_25_14_500_0.9'].
    smvi_high_buy_net_25_14_500_0.9:
        smvi high buy net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_high_buy_net_25_14_500_0.9'].
    smvi_high_sell_net_25_14_500_0.9:
        smvi high sell net (Smart Money Volume Index [AlgoAlpha]). Access this field with
        result['smvi_high_sell_net_25_14_500_0.9'].
    smvi_high_buy_cross_up_net_25_14_500_0.9:
        smvi high buy cross up net (Smart Money Volume Index [AlgoAlpha]). Access this field
        with result['smvi_high_buy_cross_up_net_25_14_500_0.9'].
    smvi_high_sell_cross_up_net_25_14_500_0.9:
        smvi high sell cross up net (Smart Money Volume Index [AlgoAlpha]). Access this field
        with result['smvi_high_sell_cross_up_net_25_14_500_0.9'].
    smvi_high_buy_cross_down_net_25_14_500_0.9:
        smvi high buy cross down net (Smart Money Volume Index [AlgoAlpha]). Access this field
        with result['smvi_high_buy_cross_down_net_25_14_500_0.9'].
    smvi_high_sell_cross_down_net_25_14_500_0.9:
        smvi high sell cross down net (Smart Money Volume Index [AlgoAlpha]). Access this field
        with result['smvi_high_sell_cross_down_net_25_14_500_0.9'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['smvi_buy_index_net_25_14_500_0.9', 'smvi_sell_index_net_25_14_500_0.9', 'smvi_net_index_net_25_14_500_0.9', 'smvi_signal_buy_net_25_14_500_0.9', 'smvi_signal_sell_net_25_14_500_0.9', 'smvi_high_buy_net_25_14_500_0.9', 'smvi_high_sell_net_25_14_500_0.9', 'smvi_high_buy_cross_up_net_25_14_500_0.9', 'smvi_high_sell_cross_up_net_25_14_500_0.9', 'smvi_high_buy_cross_down_net_25_14_500_0.9', 'smvi_high_sell_cross_down_net_25_14_500_0.9']
    df[columns] = bta.smart_money_volume_index(df['close'], df['volume'])

    # Method 2: Named result and individual column access
    result = bta.smart_money_volume_index(df['close'], df['volume'])
    df['custom_smvi_buy_index_net_25_14_500_0.9'] = result['smvi_buy_index_net_25_14_500_0.9']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.smart_money_volume_index(df['close'], df['volume']).add_prefix('smart_money_volume_index_')
    df = df.join(result)

    # Practical usage: inspect the primary output beside price
    analysis = df[['close', 'smvi_buy_index_net_25_14_500_0.9']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.smart_money_volume_index()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("smart_money_volume_index", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/smart_money_volume_index.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["smart_money_volume_index"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
