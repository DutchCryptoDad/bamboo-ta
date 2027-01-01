"""Independent arithmetic and time-boundary regressions for analytical studies."""

from collections import Counter, defaultdict
from itertools import combinations, pairwise
from math import log, pi, sqrt
from statistics import mean, stdev

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from bamboo_ta import analytics as a


def check(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9, equal_nan=True)


@pytest.mark.parametrize("length", [2, 5, 20, 35])
def test_jumps_and_bipower_use_exactly_n_log_returns(length):
    # Alternate ordinary returns with a single jump and a missing bar.
    returns = np.resize([0.001, -0.002, 0.003, -0.002, 0.001], 96)
    returns[25] = 0.31
    close = pd.Series(np.exp(np.r_[0.0, returns.cumsum()]), dtype="Float64")
    close.iloc[50] = pd.NA
    bp = a.realized_bipower_variation(close, length)
    jump = a.jump_variation(close, length)
    quart = a.realized_quarticity(close, length)
    assert bp.iloc[:length].isna().all()
    assert jump.iloc[:length].isna().all()
    for i in range(length, len(close)):
        if i - length <= 50 <= i:
            assert pd.isna(jump.iloc[i]) and pd.isna(bp.iloc[i]) and pd.isna(quart.iloc[i])
            continue
        path = returns[i - length : i]
        cross = pi / 2 * sum(abs(left * right) for left, right in pairwise(path))
        check(bp.iloc[i], cross)
        check(jump.iloc[i], max(0.0, sum(x * x for x in path) - cross))
        check(quart.iloc[i], length / 3 * sum(x**4 for x in path))


@pytest.mark.parametrize("length", [20, 35])
def test_flat_nonbinary_decimal_cannot_have_a_trend_cycle_or_reliable_skew(length):
    # Identical 100.01 prices are equal even if their computed average differs by one ulp.
    close = pd.Series([100.01] * 40)
    for fn in (
        a.rolling_slope_tstat,
        a.regression_residual_zscore,
        a.dominant_fft_period,
        a.spectral_centroid,
        a.spectral_entropy,
        a.rolling_ar1_coefficient,
        a.volume_autocorrelation,
    ):
        assert fn(close, length=length).isna().all(), fn.__name__
    assert a.volume_at_cost_skew(close, pd.Series(np.ones(len(close))), length=length).isna().all()
    straight = pd.Series(10 + 0.1 * np.arange(length))
    assert pd.isna(a.rolling_slope_tstat(straight, length=length).iloc[-1])
    assert pd.isna(a.regression_residual_zscore(straight, length=length).iloc[-1])


def test_ols_robust_slopes_kendall_and_residual_scale_with_ties():
    x = np.arange(10)
    path = pd.Series([101.0, 101.0, 102.0, 99.0, 103.0, 104.0, 110.0, 104.0, 104.0, 105.0])
    fit = stats.linregress(x, path)
    residuals = path - (fit.intercept + fit.slope * x)
    scale = sqrt(sum(e * e for e in residuals) / (len(x) - 2))
    check(a.rolling_slope_tstat(path, 10).iloc[-1], fit.slope / fit.stderr)
    check(a.regression_residual_zscore(path, 10).iloc[-1], residuals.iloc[-1] / scale)
    check(a.theil_sen_slope(path, 10).iloc[-1], stats.theilslopes(path, x).slope)
    check(a.siegel_repeated_median(path, 10).iloc[-1], stats.siegelslopes(path, x).slope)
    check(a.mann_kendall_trend(path, 10).iloc[-1], stats.kendalltau(x, path)[0])
    check(a.rolling_curvature(pd.Series(3 * x * x + 2 * x + 1.0), 10).iloc[-1], 6.0)
    # Use predictive standard error at x=n, not the fitted mean standard error.
    augmented = np.column_stack([np.ones(len(x)), x])
    v = np.array([1.0, len(x)])
    leverage = v @ np.linalg.inv(augmented.T @ augmented) @ v
    half_width = stats.t.ppf(0.975, len(x) - 2) * scale * sqrt(1 + leverage)
    check(a.regression_prediction_interval(path, 10).iloc[-1], half_width)


def test_normalized_spectral_and_permutation_entropy():
    pure = pd.Series(np.sin(2 * pi * np.arange(32) / 8))
    check(a.dominant_fft_period(pure, 32).iloc[-1], 8)
    check(a.spectral_entropy(pure, 32).iloc[-1], 0)
    check(a.spectral_centroid(pure, 32).iloc[-1], 1 / 8)
    # A single impulse has equal power in all non-DC bins.
    impulse = pd.Series([1.0, *([0.0] * 31)])
    check(a.spectral_entropy(impulse, 32).iloc[-1], 1.0)
    values = [1, 3, 2, 2, 3, 2, 1, 1, 2, 3, 2, 3]
    counts = Counter(
        tuple(sorted(range(3), key=values[i : i + 3].__getitem__)) for i in range(len(values) - 2)
    )
    p = [v / (len(values) - 2) for v in counts.values()]
    check(
        a.permutation_entropy(pd.Series(values), len(values)).iloc[-1],
        -sum(q * log(q) for q in p) / log(6),
    )


def test_embedding_matches_without_rounding_or_self_bias():
    # 0.2 * sd is below one, so only equal integer blocks can match.
    values = [1, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2]
    n = len(values)

    def matching_pairs(m):
        return sum(values[i : i + m] == values[j : j + m] for i, j in combinations(range(n - 2), 2))

    def phi(m):
        count = Counter(tuple(values[i : i + m]) for i in range(n - m + 1))
        total = sum(count.values())
        return sum((v / total) * log(v / total) for v in count.values())

    x = pd.Series(values)
    check(a.sample_entropy(x, n).iloc[-1], -log(matching_pairs(3) / matching_pairs(2)))
    check(a.approximate_entropy(x, n).iloc[-1], phi(2) - phi(3))
    assert pd.isna(a.sample_entropy(pd.Series(np.arange(n)), n).iloc[-1])


@pytest.mark.parametrize(
    ("fn", "key", "reduce"),
    [
        (a.intraday_seasonality, lambda t: (t.hour, t.minute), mean),
        (a.weekday_return_profile, lambda t: t.weekday(), mean),
        (a.hour_of_week_volatility, lambda t: (t.weekday(), t.hour), stdev),
    ],
)
def test_previous_observations_only_even_across_dst(fn, key, reduce):
    idx = pd.date_range("2024-10-10", periods=24 * 28, freq="h", tz="Europe/Amsterdam")
    prices = pd.Series(np.exp(0.04 * np.sin(np.arange(len(idx)) / 3)), index=idx)
    prior = defaultdict(list)
    expected = []
    for i, t in enumerate(idx):
        history = prior[key(t)]
        expected.append(reduce(history[-2:]) if len(history) >= 2 else np.nan)
        if i:
            history.append(prices.iloc[i] / prices.iloc[i - 1] - 1)
    actual = fn(prices, length=2)
    assert actual.index.equals(idx)
    check(actual, expected)
    # A last-bar shock must not change its own historical estimate.
    prices.iloc[-1] *= 100
    check(fn(prices, length=2), expected)


def test_opening_session_gaps_and_levels_do_not_read_the_current_day_end():
    idx = pd.date_range("2024-03-26", periods=9, freq="8h", tz="Europe/Amsterdam")
    high = pd.Series([11, 12, 14, 18, 19, 20, 12, 15, 50], index=idx)
    low = pd.Series([9, 8, 7, 17, 14, 12, 10, 8, 7], index=idx)
    opens = pd.Series([10, 11, 12, 18, 17, 18, 10, 11, 10], index=idx)
    closes = pd.Series([10, 11, 12, 18, 15, 14, 11, 12, 15], index=idx)
    volume = pd.Series([1, 1, 1, 2, 2, 2, 4, 8, 400], index=idx)
    n = np.nan
    check(a.opening_range(high, low, length=2), [n, 4, 4, n, 5, 5, n, 7, 7])
    check(a.previous_session_levels(high, low), [n, n, n, 10.5, 10.5, 10.5, 16, 16, 16])
    check(a.session_volume_curve(volume, length=2), [n] * 6 + [4 / 4.5, 12 / 4.5, 412 / 4.5])
    check(
        a.session_range_percentile(high, low, length=2, quantile=0.5),
        [n] * 6 + [2 / 7.5, 7 / 7.5, 43 / 7.5],
    )
    check(a.session_gap_fill(opens, high, low, closes), [n, n, n, 1 / 6, 4 / 6, 1, 0.5, 1, 1])
    check(a.overnight_return(opens, closes), [n] * 3 + [0.5] * 3 + [-4 / 14] * 3)
    check(a.time_to_session_extreme(high), [0, 1, 2] * 3)
