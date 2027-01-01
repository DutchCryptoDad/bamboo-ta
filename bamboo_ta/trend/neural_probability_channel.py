"""Bamboo TA calculations for neural probability channel."""

# -*- coding: utf-8 -*-
# neural_probability_channel.py

import numpy as np
import pandas as pd

from bamboo_ta.utils import crossover, crossunder, finalize_dataframe, get_offset, verify_series


def _fmt(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return str(value)


def _true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)


def _rma_seeded(series: pd.Series, length: int) -> pd.Series:
    out = pd.Series(np.nan, index=series.index, dtype=float)
    if len(series) < length or length <= 0:
        return out
    seed = series.iloc[:length].mean()
    out.iloc[length - 1] = seed
    out_values = out.to_numpy(copy=True)
    series_values = series.to_numpy()
    for i in range(length, len(series)):
        prev = out_values[i - 1]
        out_values[i] = ((prev * (length - 1)) + series_values[i]) / length
    out.iloc[:] = out_values
    return out


def neural_probability_channel(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    length: int = 24,
    smoothness: float = 8.0,
    regression_alpha: float = 2.0,
    mult_inner: float = 1.5,
    mult_outer: float = 2.5,
    offset: int = 0,
    fillna: bool | float | str | None = None,
    prefix: str = "",
) -> pd.DataFrame:
    """Neural Probability Channel [AlgoPoint]."""
    length = max(int(length), 3)
    smoothness = max(float(smoothness), 0.1)
    regression_alpha = max(float(regression_alpha), 0.1)
    mult_inner = float(mult_inner)
    mult_outer = float(mult_outer)
    offset = get_offset(offset)

    min_period = length + 2
    high = verify_series(high, min_period)
    low = verify_series(low, min_period)
    close = verify_series(close, min_period)
    if high is None or low is None or close is None:
        return None

    src = (high + low + close) / 3.0  # hlc3 in Pine

    # Pine loop uses get_weight(i, 0, h, r), which is bar-invariant for i.
    idx = np.arange(length, dtype=float)
    weights = np.power(
        1.0 + (idx * idx) / (2.0 * regression_alpha * (smoothness**2)),
        -regression_alpha,
    )
    weight_sum = float(np.sum(weights))

    y_hat = np.full(len(src), np.nan, dtype=float)
    src_vals = src.to_numpy(dtype=float)
    for i in range(length - 1, len(src)):
        window = src_vals[i - length + 1 : i + 1][::-1]  # Pine order: src[0], src[1], ...
        if np.isnan(window).any():
            continue
        y_hat[i] = float(np.sum(window * weights) / weight_sum)
    y_hat = pd.Series(y_hat, index=src.index, dtype=float)

    mean_dev = np.full(len(src), np.nan, dtype=float)
    y_hat_values = y_hat.to_numpy()
    for i in range(length - 1, len(src)):
        window = src_vals[i - length + 1 : i + 1][::-1]
        base = y_hat_values[i]
        if np.isnan(base) or np.isnan(window).any():
            continue
        mean_dev[i] = float(np.mean(np.abs(window - base)))
    mean_deviation = pd.Series(mean_dev, index=src.index, dtype=float)

    tr = _true_range(high, low, close)
    atr = _rma_seeded(tr, length)
    volatility = (mean_deviation + atr) / 2.0

    upper_inner = y_hat + (volatility * mult_inner)
    lower_inner = y_hat - (volatility * mult_inner)
    upper_outer = y_hat + (volatility * mult_outer)
    lower_outer = y_hat - (volatility * mult_outer)

    is_uptrend = (y_hat > y_hat.shift(1)).astype(int)
    long_signal = crossover(close, lower_outer).astype(int)
    short_signal = crossunder(close, upper_outer).astype(int)
    trend_bull = crossover(close, y_hat).astype(int)
    trend_bear = crossunder(close, y_hat).astype(int)

    suffix = (
        f"{length}_{_fmt(smoothness)}_{_fmt(regression_alpha)}_"
        f"{_fmt(mult_inner)}_{_fmt(mult_outer)}"
    )
    result = pd.DataFrame(
        {
            f"npc_baseline_{suffix}": y_hat,
            f"npc_upper_inner_{suffix}": upper_inner,
            f"npc_lower_inner_{suffix}": lower_inner,
            f"npc_upper_outer_{suffix}": upper_outer,
            f"npc_lower_outer_{suffix}": lower_outer,
            f"npc_is_uptrend_{suffix}": is_uptrend,
            f"npc_long_signal_{suffix}": long_signal,
            f"npc_short_signal_{suffix}": short_signal,
            f"npc_trend_bull_{suffix}": trend_bull,
            f"npc_trend_bear_{suffix}": trend_bear,
        },
        index=close.index,
    )

    if prefix:
        result = result.add_prefix(f"{prefix}_")

    return finalize_dataframe(result, offset=offset, fillna=fillna)


neural_probability_channel.__doc__ = """
Name:
    Neural Probability Channel [AlgoPoint]

Description:
    Pine Script conversion of "Neural Probability Channel [AlgoPoint]".
        It computes a Rational Quadratic kernel-regression baseline on `hlc3`,
        blends mean deviation with ATR-style volatility, and builds inner/outer
        channel bands for reversion and trend-cross signals.

        Key Features:
        - Rational Quadratic kernel baseline (`y_hat`)
        - Hybrid volatility: average of mean deviation and ATR-like volatility
        - Inner and outer channel envelopes
        - Mean-reversion and baseline trend-cross signal flags

        Based on TradingView script:
        "Neural Probability Channel [AlgoPoint]"

Formula:
    - `src = hlc3`
        - `y_hat = sum(src[i] * w(i)) / sum(w(i)), i=0..length-1`
        where `w(i) = (1 + i^2 / (2*r*h^2))^(-r)`
        - `mean_deviation = avg(abs(src[i] - y_hat), i=0..length-1)`
        - `volatility = (mean_deviation + ATR(length)) / 2`
        - `upper/lower inner = y_hat +/- volatility * mult_inner`
        - `upper/lower outer = y_hat +/- volatility * mult_outer`
        - `long_signal = crossover(close, lower_outer)`
        - `short_signal = crossunder(close, upper_outer)`
        - `trend_bull = crossover(close, y_hat)`
        - `trend_bear = crossunder(close, y_hat)`

Sources:
    Bamboo TA implementation in bamboo_ta.trend.neural_probability_channel. See Description
    and More info for background and references.

Availability:
    Leading missing rows on the default reference input: 23
    (npc_baseline_24_8_2_1.5_2.5, npc_upper_inner_24_8_2_1.5_2.5,
    npc_lower_inner_24_8_2_1.5_2.5, npc_upper_outer_24_8_2_1.5_2.5,
    npc_lower_outer_24_8_2_1.5_2.5); 0 (npc_is_uptrend_24_8_2_1.5_2.5,
    npc_long_signal_24_8_2_1.5_2.5, npc_short_signal_24_8_2_1.5_2.5,
    npc_trend_bull_24_8_2_1.5_2.5, npc_trend_bear_24_8_2_1.5_2.5).

Interpretation:
    Compare the upper and lower boundaries on the same bar. A widening spread indicates
    expansion of the envelope.

Parameters:
    - high (pandas.Series): High prices.
    - low (pandas.Series): Low prices.
    - close (pandas.Series): Closing prices.
    - length (int): Primary lookback length. Default is 24.
    - smoothness (float): Used in smoothness ** 2. Default is 8.0.
    - regression_alpha (float): Used in _fmt(regression_alpha). Default is 2.0.
    - mult_inner (float): Used in _fmt(mult_inner). Default is 1.5.
    - mult_outer (float): Used in _fmt(mult_outer). Default is 2.5.
    - offset (int): Number of rows to shift the result. Default is 0.
    - fillna (bool | float | str | None): Optional missing-value fill directive. Default is None.
    - prefix (str): Optional prefix applied to output names. Default is ''.

Returns:
    pd.DataFrame: Columns ``npc_baseline_24_8_2_1.5_2.5``, ``npc_upper_inner_24_8_2_1.5_2.5``, ``npc_lower_inner_24_8_2_1.5_2.5``, ``npc_upper_outer_24_8_2_1.5_2.5``, ``npc_lower_outer_24_8_2_1.5_2.5``, ``npc_is_uptrend_24_8_2_1.5_2.5``, ``npc_long_signal_24_8_2_1.5_2.5``, ``npc_short_signal_24_8_2_1.5_2.5``, ``npc_trend_bull_24_8_2_1.5_2.5``, ``npc_trend_bear_24_8_2_1.5_2.5``.

Column meaning + practical usage:
    npc_baseline_24_8_2_1.5_2.5:
        npc baseline (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_baseline_24_8_2_1.5_2.5'].
    npc_upper_inner_24_8_2_1.5_2.5:
        npc upper inner (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_upper_inner_24_8_2_1.5_2.5'].
    npc_lower_inner_24_8_2_1.5_2.5:
        npc lower inner (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_lower_inner_24_8_2_1.5_2.5'].
    npc_upper_outer_24_8_2_1.5_2.5:
        npc upper outer (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_upper_outer_24_8_2_1.5_2.5'].
    npc_lower_outer_24_8_2_1.5_2.5:
        npc lower outer (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_lower_outer_24_8_2_1.5_2.5'].
    npc_is_uptrend_24_8_2_1.5_2.5:
        npc is uptrend (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_is_uptrend_24_8_2_1.5_2.5'].
    npc_long_signal_24_8_2_1.5_2.5:
        npc long signal (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_long_signal_24_8_2_1.5_2.5'].
    npc_short_signal_24_8_2_1.5_2.5:
        npc short signal (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_short_signal_24_8_2_1.5_2.5'].
    npc_trend_bull_24_8_2_1.5_2.5:
        npc trend bull (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_trend_bull_24_8_2_1.5_2.5'].
    npc_trend_bear_24_8_2_1.5_2.5:
        npc trend bear (Neural Probability Channel [AlgoPoint]). Access this field with
        result['npc_trend_bear_24_8_2_1.5_2.5'].

Examples:
    import bamboo_ta as bta
    import pandas as pd

    # Method 1: Direct multi-column assignment
    columns = ['npc_baseline_24_8_2_1.5_2.5', 'npc_upper_inner_24_8_2_1.5_2.5', 'npc_lower_inner_24_8_2_1.5_2.5', 'npc_upper_outer_24_8_2_1.5_2.5', 'npc_lower_outer_24_8_2_1.5_2.5', 'npc_is_uptrend_24_8_2_1.5_2.5', 'npc_long_signal_24_8_2_1.5_2.5', 'npc_short_signal_24_8_2_1.5_2.5', 'npc_trend_bull_24_8_2_1.5_2.5', 'npc_trend_bear_24_8_2_1.5_2.5']
    df[columns] = bta.neural_probability_channel(df['high'], df['low'], df['close'])

    # Method 2: Named result and individual column access
    result = bta.neural_probability_channel(df['high'], df['low'], df['close'])
    df['custom_npc_baseline_24_8_2_1.5_2.5'] = result['npc_baseline_24_8_2_1.5_2.5']
    print(result.tail())

    # Method 3: Index-aligned join with collision-safe names
    result = bta.neural_probability_channel(df['high'], df['low'], df['close']).add_prefix('neural_probability_channel_')
    df = df.join(result)

    # Practical usage: align the channel with price for analysis or plotting
    band_view = df[['close', 'npc_upper_inner_24_8_2_1.5_2.5', 'npc_lower_inner_24_8_2_1.5_2.5']].dropna()

    # Method 4: Call through the pandas accessor
    result = df.bta.neural_probability_channel()

    # Method 5: Combine features in a pipeline
    import bamboo_ta as bta
    pipeline = bta.IndicatorPipeline()
    pipeline.add("neural_probability_channel", alias="feature")
    features = pipeline.run(df.copy(), show_progress=False)
    result = pipeline.get_result("feature")

More info:
    - Pine logic from: interesting_pinescripts/neural_probability_channel.pine
"""


def test():
    """Run the generic indicator test harness."""
    try:
        from bamboo_ta import test_indicator

        test_indicator(globals()["neural_probability_channel"])
    except ImportError:
        print("Error: Could not import test_indicator from bamboo_ta")
    except Exception as exc:
        print(f"Error during testing: {exc}")


if __name__ == "__main__":
    test()
