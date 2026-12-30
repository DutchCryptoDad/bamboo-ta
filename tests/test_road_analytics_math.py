"""Scalar references, causality and parameter checks for the analytical collection.

The references operate on one window at a time using NumPy, closed forms and
independent SciPy estimators. There are no calls to the analytical kernels.
"""

import inspect
from collections import Counter
from itertools import combinations, groupby, pairwise
from math import log, pi, sqrt

import numpy as np
import pandas as pd
import pytest
from scipy import signal, stats

from bamboo_ta import analytics


def inputs():
    rng = np.random.default_rng(9820)
    idx = pd.date_range("2024-01-01", periods=240, freq="8h", tz="UTC")
    x = np.arange(len(idx))
    c = 100 + 0.02 * x + 2 * np.sin(0.39 * x) + rng.normal(size=len(idx))
    o = np.r_[100, c[:-1]] + rng.normal(size=len(idx))
    v = rng.uniform(100, 300, len(idx))
    b = 100 + 0.01 * x + np.sin(0.22 * x) + rng.normal(size=len(idx))
    data = {
        "close": c,
        "open_": o,
        "volume": v,
        "high": np.maximum(o, c) + 0.5,
        "low": np.minimum(o, c) - 0.4,
        "benchmark": b,
    }
    price = pd.DataFrame(data, index=idx)
    # Force both advances and declines in the last row.
    universe = price[["close", "open_", "benchmark"]].copy()
    universe["inverse"] = 200 - c
    volumes = universe * 2 + 10
    return dict(price.items()) | {"universe": universe, "universe_volume": volumes}


def settings(name, alternate):
    params = inspect.signature(getattr(analytics, name)).parameters
    return {
        k: p.default
        if not alternate
        else p.default + (2 if k == "length" else 1)
        if isinstance(p.default, int)
        else p.default * 0.9
        for k, p in params.items()
        if p.default is not inspect.Parameter.empty
        and k not in ("fillna", "prefix", "offset", "lookahead")
    }


def call(name, data, parameters):
    fn = getattr(analytics, name)
    return fn(**{k: data[k] for k in inspect.signature(fn).parameters if k in data}, **parameters)


@pytest.mark.parametrize("name", analytics.__all__)
@pytest.mark.parametrize("alternate", [False, True])
def test_closed_bar_calls(name, alternate):
    p = settings(name, alternate)
    d = inputs()
    if alternate and not p:
        d = {k: x.iloc[:-5] for k, x in d.items()}
    y = call(name, d, p)
    cut = 179
    z = call(name, {k: x.iloc[:cut] for k, x in d.items()}, p)
    assert y.index.equals(d["close"].index)
    assert y.name == name
    np.testing.assert_allclose(z, y.iloc[:cut], rtol=0, atol=1e-9)
    bad = {k: x.copy() for k, x in d.items()}
    for x in bad.values():
        x.iloc[cut:] *= 1.5
    future = call(name, bad, p)
    np.testing.assert_allclose(z, future.iloc[:cut], rtol=0, atol=1e-9)
    if "length" in p:
        with pytest.raises(ValueError):
            call(name, d, p | {"length": 0})


def fit(y, x=None):
    if x is None:
        x = np.arange(len(y))
    return stats.linregress(x, y)


def residual(y, x):
    fit_x = fit(y, x)
    return y - fit_x.intercept - x * fit_x.slope


def rolling(x, n, f):
    return np.array([f(x[i - n : i]) for i in range(n, len(x) + 1)])


def entropy(x):
    return stats.entropy(list(Counter(x).values()))


def last_run(x):
    return len([list(g) for k, g in groupby(x)][-1])


def scale(r, dfa):
    values = []
    sizes = np.unique(np.geomspace(4, len(r), 6).astype(int))
    for n in sizes:
        agg = []
        for j in range(len(r), n - 1, -n):
            v = r[j - n : j]
            y = (v - v.mean()).cumsum()
            if dfa:
                agg.extend(residual(y, np.arange(n)) ** 2)
            else:
                agg.append(np.ptp(y) / np.std(v, ddof=1))
        values.append(sqrt(np.mean(agg)) if dfa else np.mean(agg))
    return fit(np.log(values), np.log(sizes)).slope


def check(name, data, alternate, expected):
    p = settings(name, alternate)
    y = call(name, data, p)
    target = expected(p) if callable(expected) else expected
    np.testing.assert_allclose(y.iloc[-1], target, atol=1e-9, rtol=0, err_msg=name)


@pytest.mark.parametrize("alt", [False, True])
def test_state_and_robust_statistics(alt):
    data = inputs()
    c = data["close"].to_numpy()
    r = np.log(c[1:] / c[:-1])
    n = 20 + 2 * alt
    m = 30 + 2 * alt

    def test(name, y):
        check(name, data, alt, y)

    test("rolling_hurst_rs", lambda p: scale(r[-p["length"] :], False))
    test("detrended_fluctuation_exponent", lambda p: scale(r[-p["length"] :], True))
    test(
        "variance_ratio_test",
        np.var(np.log(c[-m + 3 :] / c[-m - 1 : -4]), ddof=1) / (4 * r[-m:].var(ddof=1)),
    )
    changes = r[-m:] > 0
    runs = 1 + np.sum(changes[1:] != changes[:-1])
    mu = 2.0 * changes.sum() * (~changes).sum() / m
    test("runs_test_zscore", (runs - 1 - mu) / sqrt(mu * (mu - 1) / (m - 1)))
    up = r[-n - 1 :] > 0
    test("sign_persistence", np.mean(up[1:] == up[:-1]))
    test("transition_probabilities", np.mean(up[1:][up[:-1]]))
    test("regime_dwell_time", last_run(c[n - 1 :] > rolling(c, n, np.mean)))
    test("time_under_trend", np.mean((c[n - 1 :] < rolling(c, n, np.mean))[-n:]))
    for name in ["cusum_breaks", "page_hinkley_change"]:
        k = settings(name, alt)["limit"]
        pa = name.startswith("page")
        upper = lower = 0
        events = []
        for i in range(n, len(r)):
            z = (r[i] - r[i - n : i].mean()) / r[i - n : i].std(ddof=1)
            upper = max(0, upper + z - (0.05 if pa else 0.5))
            lower = min(0, lower + z + 0.5)
            direction = int(upper >= k) - int((not pa) and lower <= -k)
            if direction:
                upper = lower = 0
            events.append(direction)
        np.testing.assert_array_equal(call(name, data, settings(name, alt)).iloc[n + 1 :], events)
    p = settings("bayesian_change_probability", alt)

    def evidence(v):
        # Integrate the shared normal mean through the full marginal covariance.
        return stats.multivariate_normal.logpdf(
            v, cov=p["noise"] ** 2 * (np.eye(len(v)) + np.ones((len(v), len(v))))
        )

    obs = r[-m:]
    null = np.exp(evidence(obs)) * (1 - p["hazard"])
    change = (
        np.mean([np.exp(evidence(obs[:j]) + evidence(obs[j:])) for j in range(1, m)]) * p["hazard"]
    )
    test("bayesian_change_probability", change / (null + change))
    step = {"close": pd.Series([100.0, 110.0, 121.0, 106.0, 100.0])}
    for name, expected in [
        ("directional_change_events", [0, 1, 0, -1, 0]),
        ("directional_change_overshoot", [np.nan, 0, 0.1, 0, 100 / 106 - 1]),
    ]:
        np.testing.assert_allclose(
            call(name, step, settings(name, alt)), expected, atol=1e-9, rtol=0
        )
    x = c[-n:]
    mad = stats.median_abs_deviation(x)
    med = np.median(x)
    test("median_absolute_deviation", mad)
    test("robust_zscore", (x[-1] - med) / (1.4826 * mad))
    test("hampel_filter", lambda p: med if abs(x[-1] - med) > 1.4826 * mad * p["limit"] else x[-1])
    test("winsorized_mean", lambda p: stats.mstats.winsorize(x, limits=p["fraction"]).mean())
    test("trimmed_mean", lambda p: stats.trim_mean(x, p["fraction"]))
    a, b = np.percentile(x, [25, 75])
    test("interquartile_range", stats.iqr(x))
    test("bowley_skewness", ((b - med) - (med - a)) / (b - a))
    test(
        "medcouple",
        np.median([(u + v - 2 * med) / (v - u) for u in x if u < med for v in x if v > med]),
    )
    u = (x - med) / (9 * mad)
    mask = np.abs(u) < 1
    test(
        "biweight_midvariance",
        n
        * sum((x[mask] - med) ** 2 * (1 - u[mask] ** 2) ** 4)
        / sum((1 - u[mask] ** 2) * (1 - 5 * u[mask] ** 2)) ** 2,
    )
    h = n // 2 + 1
    test(
        "qn_scale",
        sorted(abs(v - u) for u, v in combinations(x, 2))[h * (h - 1) // 2 - 1]
        / (sqrt(2) * stats.norm.ppf(0.625)),
    )
    test("rolling_mode", stats.mode(x).mode)
    test("percentile_rank", stats.percentileofscore(x, x[-1]) / 100)


@pytest.mark.parametrize("alt", [False, True])
def test_volatility_and_regression(alt):
    data = inputs()
    c, o, h, low_price_value = [data[k].to_numpy() for k in ["close", "open_", "high", "low"]]
    n = 20 + 2 * alt

    def test(name, y):
        check(name, data, alt, y)

    x = c[-n:]
    h, low_price_value, o = [v[-n:] for v in [h, low_price_value, o]]
    r = np.diff(np.log(c))
    y = r[-n:]
    g = np.log(o / c[-n - 1 : -1])
    body = np.log(x / o)
    u, d = np.log(h / o), np.log(low_price_value / o)
    rs = np.mean(u * (u - body) + d * (d - body))
    test("rogers_satchell_volatility", sqrt(rs))
    test("garman_klass_volatility", sqrt(np.mean(0.5 * (u - d) ** 2 - (2 * log(2) - 1) * body**2)))
    k = 0.34 / (1.34 + (n + 1) / (n - 1))
    test("yang_zhang_volatility", sqrt(g.var(ddof=1) + k * body.var(ddof=1) + (1 - k) * rs))
    bp = pi / 2 * np.dot(abs(y[:-1]), abs(y[1:]))
    test("realized_bipower_variation", bp)
    test("jump_variation", max(0, y @ y - bp))
    test("realized_quarticity", n * sum(v**4 for v in y) / 3)
    test("upside_semivariance", sum(v**2 for v in y if v > 0) / n)
    test("downside_semivariance", sum(v**2 for v in y if v < 0) / n)
    test("volatility_of_volatility", np.std(rolling(r, n, lambda z: z.std(ddof=1))[-n:], ddof=1))
    var = r[0] ** 2
    for v in r[1:]:
        var += 2 / (n + 1) * (v * v - var)
    test("ewma_variance", var)
    test("har_volatility_forecast", np.sqrt(np.mean([np.mean(r[-i:] ** 2) for i in (1, 5, n)])))
    test("volatility_term_slope", r[-2 * n :].std(ddof=1) - y.std(ddof=1))
    t = np.arange(n)
    b = stats.theilslopes(x).slope
    test("theil_sen_slope", b)
    test("siegel_repeated_median", stats.siegelslopes(x).slope)
    a = np.median(x - t * b)
    for _ in range(10):
        e = x - a - b * t
        scale = 1.345 * 1.4826 * stats.median_abs_deviation(e)
        b, a = np.polyfit(t, x, 1, w=np.sqrt(1 / np.maximum(abs(e), scale)))
    test("huber_trend", b)
    q = settings("quantile_regression_channel", alt)["quantile"]
    choices = []
    for i, j in combinations(t, 2):
        line = x[i] + (x[j] - x[i]) / (j - i) * (t - i)
        e = x - line
        choices.append((sum(e * (q - (e < 0))), line[-1]))
    value = call(
        "quantile_regression_channel", data, settings("quantile_regression_channel", alt)
    ).iloc[-1]
    low = min(choices)[0]
    assert any(abs(loss - low) < 1e-9 and abs(value - y) < 1e-9 for loss, y in choices)
    test("rolling_log_trend", fit(np.log(x)).slope)
    e = residual(x, t)
    sd = sqrt(e @ e / (n - 2))
    test(
        "regression_prediction_interval",
        stats.t.ppf(0.975, n - 2) * sd * sqrt(1 + 1 / n + (n - t.mean()) ** 2 / (n * t.var())),
    )
    test("mann_kendall_trend", stats.kendalltau(t, x).statistic)
    test("regression_residual_zscore", e[-1] / sd)
    test("rolling_slope_tstat", fit(x).slope / fit(x).stderr)
    test("segmented_trend_break", fit(x[n // 2 :]).slope - fit(x[: n // 2]).slope)
    test("rolling_curvature", 2 * np.polyfit(t, x, 2)[0])
    test("trend_line_violations", (abs(e) > 2 * sd).sum())


@pytest.mark.parametrize("alt", [False, True])
def test_recursive_filters_and_cycles(alt):
    data = inputs()
    c = data["close"].to_numpy()
    n = 20 + alt * 2
    x = c[-n:]

    def test(name, y):
        check(name, data, alt, y)

    for name in ("kalman_local_level", "kalman_local_trend"):
        q = settings(name, alt)["process_noise"]
        if name.endswith("level"):
            m, var = c[0], 1.0
            for v in c[1:]:
                var = 1 / (1 + 1 / (var + q))
                m = m + (v - m) * var
            test(name, m)
        else:
            level, speed = c[0], 0.0
            p00, p01, p11 = 1.0, 0.0, 1.0
            for v in c[1:]:
                forecast = level + speed
                p00, p01, p11 = p00 + 2 * p01 + p11 + q, p01 + p11, p11 + q
                level = forecast + p00 * (v - forecast) / (1 + p00)
                speed += p01 * (v - forecast) / (1 + p00)
                p00, p01, p11 = p00 / (1 + p00), p01 / (1 + p00), p11 - p01 * p01 / (1 + p00)
            test(name, speed)
    for name in ("alpha_beta_filter", "holt_linear_smoothing"):
        p = settings(name, alt)
        a, b = p["alpha"], p["beta"]
        level, trend = c[0], 0.0
        for value in c[1:]:
            old = level
            level = a * value + (1 - a) * (old + trend)
            trend = (1 - b) * trend + b * ((value if name == "alpha_beta_filter" else level) - old)
        test(name, level)
    beta = settings("one_euro_filter", alt)["beta"]
    m, d = c[0], 0.0
    for i in range(1, len(c)):
        d = (d + c[i] - c[i - 1]) / 2
        k = 2 * pi * (0.05 + beta * abs(d))
        m = (m + k * c[i]) / (1 + k)
    test("one_euro_filter", m)
    g = 15 + alt * 2
    test("trailing_savitzky_golay", np.polyval(np.polyfit(np.arange(g), c[-g:], 2), g - 1))
    test(
        "gaussian_causal_filter",
        np.average(x[::-1], weights=stats.norm.pdf(np.arange(n), scale=n / 3)),
    )
    f = sqrt(2) * pi / (2 * n)
    a = (np.cos(f) + np.sin(f) - 1) / np.cos(f)
    u = np.exp(-2 * f)
    b = 2 * u * np.cos(2 * f)
    hp = [0.0, (1 - a / 2) ** 2 * (c[1] - c[0])]
    lp = [0.0, (1 - b + u * u) / 2 * hp[-1]]
    for i in range(2, len(c)):
        hp.append(
            (1 - a / 2) ** 2 * (c[i] - 2 * c[i - 1] + c[i - 2])
            + 2 * (1 - a) * hp[-1]
            - (1 - a) ** 2 * hp[-2]
        )
        lp.append((1 - b + u * u) / 2 * (hp[-1] + hp[-2]) + b * lp[-1] - u * u * lp[-2])
    test("ehlers_roofing_filter", lp[-1])
    for name, coeff in [
        ("butterworth_lowpass", signal.butter(2, 2 / n)),
        ("chebyshev_lowpass", signal.cheby1(2, 0.5, 2 / n)),
    ]:
        b, a = coeff
        test(name, signal.lfilter(b, a, c - c[0])[-1] + c[0] * b.sum() / a.sum())
    shrink = min(1.0, np.diff(c)[-n:].var() / (2 * x.var()))
    test("causal_wiener_filter", shrink * x.mean() + (1 - shrink) * x[-1])
    test("median_hybrid_filter", sorted((x.mean(), np.median(x), x[-1]))[1])
    n = 32 + alt * 2
    x = c[-n:]
    f = np.arange(1, n // 2 + 1) / n
    p = abs(np.exp(-2j * pi * np.outer(f, np.arange(n))) @ x) ** 2
    test("spectral_entropy", stats.entropy(p) / log(len(f)))
    test("spectral_centroid", np.average(f, weights=p))
    test("dominant_fft_period", 1 / f[p.argmax()])
    t = np.arange(n) / 3
    frequencies = np.linspace(3 / n, 3 * (n - 1) / (2 * n), 2 * n)
    powers = []
    for freq in frequencies:
        design = np.array([np.sin(2 * pi * freq * t), np.cos(2 * pi * freq * t)]).T
        coef = np.linalg.lstsq(design, x - x.mean(), rcond=None)[0]
        powers.append(np.linalg.norm(design @ coef))
    test("lomb_scargle_period", 1 / frequencies[np.argmax(powers)])
    lags = np.arange(1, n // 2 + 1)
    ac = np.correlate(x - x.mean(), x - x.mean(), mode="full")[n : n + n // 2]
    best = max(range(3, n // 2 + 1), key=lambda period: abs(ac @ np.exp(2j * pi * lags / period)))
    test("autocorrelation_periodogram", best)
    test("wavelet_band_energy", np.sum((x[::2] - x[1::2]) ** 2) / 2)
    test(
        "permutation_entropy", entropy(tuple(x[i : i + 3].argsort()) for i in range(n - 2)) / log(6)
    )
    counts, mean_logs = [], []
    for length in (2, 3):
        blocks = np.array([x[i : i + length] for i in range(n - length + 1)])
        from scipy.spatial.distance import cdist

        matching = cdist(blocks, blocks, metric="chebyshev") <= 0.2 * x.std()
        counts.append(np.triu(matching[: n - 2, : n - 2], 1).sum())
        mean_logs.append(np.log(matching.mean(axis=1)).mean())
    test("sample_entropy", log(counts[0] / counts[1]) if counts[1] else np.nan)
    test("approximate_entropy", mean_logs[0] - mean_logs[1])
    bits = "".join("1" if v > np.median(x) else "0" for v in x)
    dictionary = set()
    count = 0
    while bits:
        k = 1
        while k < len(bits) and bits[:k] in dictionary:
            k += 1
        dictionary.add(bits[:k])
        count += 1
        bits = bits[k:]
    test("lempel_ziv_complexity", count)
    bits = x > np.median(x)
    test(
        "mutual_information",
        entropy(bits[:-1]) + entropy(bits[1:]) - entropy(pairwise(bits)),
    )
    corr = np.corrcoef([x[:-2], x[1:-1], x[2:]])
    a, b, d = corr[0, 1], corr[0, 2], corr[1, 2]
    test("partial_autocorrelation", (b - a * d) / sqrt((1 - a * a) * (1 - d * d)))


@pytest.mark.parametrize("alt", [False, True])
def test_momentum_reversion_structure(alt):
    data = inputs()
    c, h, low_price_value, b = [data[k].to_numpy() for k in ("close", "high", "low", "benchmark")]
    n = 20 + alt * 2
    r = np.diff(c) / c[:-1]
    z = np.diff(b) / b[:-1]
    x, y = r[-n:], z[-n:]

    def test(name, y):
        check(name, data, alt, y)

    test("skip_period_momentum", c[-2] / c[-n - 2] - 1)
    test("risk_adjusted_momentum", x.mean() / x.std(ddof=1))
    test("residual_momentum", np.prod(1 + residual(x, y)[-5:]) - 1)
    test("path_consistency", np.sign(x).mean())
    test("frog_in_pan_momentum", np.sign(c[-n - 1] - c[-1]) * np.sign(x).mean())
    test("return_reversal_score", -stats.zscore(x, ddof=1)[-1])
    slope = fit(x[1:], x[:-1]).slope
    test("momentum_half_life", -log(2) / log(slope) if 0 < slope < 1 else np.nan)
    test(
        "up_down_capture_momentum",
        x[y > 0].sum() / y[y > 0].sum() - x[y < 0].sum() / y[y < 0].sum(),
    )
    test("momentum_breadth_by_horizon", np.mean([c[-1] > c[-1 - i] for i in (1, n // 2, n)]))
    test("return_acceleration_zscore", stats.zscore(np.diff(r)[-n:], ddof=1)[-1])
    test("record_high_intensity", np.mean([c[i] > max(c[i - n : i]) for i in range(-n, 0)]))
    test("momentum_turnover", np.mean(np.diff(np.sign(r[-n - 1 :])) != 0))
    m = 30 + alt * 2
    line = fit(c[-m + 1 :], c[-m:-1])
    phi = line.slope
    test("rolling_ar1_coefficient", phi)
    test("ou_half_life", -log(2) / log(phi) if 0 < phi < 1 else np.nan)
    test("ou_equilibrium_distance", c[-1] - line.intercept / (1 - phi) if 0 < phi < 1 else np.nan)
    test("stationary_spread_test", (phi - 1) / line.stderr)
    d = rolling(c, n, lambda w: stats.zscore(w, ddof=1)[-1])
    test("mean_crossing_rate", np.mean(np.diff(np.sign(d[-n - 1 :])) != 0))
    outside = abs(d) > 1
    k = last_run(outside) if outside[-1] else 0
    test("excursion_duration", k)
    test("excursion_area", sum(abs(d[-k:])) if k else 0)
    test("reversion_hit_rate", np.mean(~outside[-n:][outside[-n - 1 : -1]]))
    test("reversion_speed", abs(d[-2]) - abs(d[-1]))
    test("band_occupancy", np.mean(~outside[-n:]))
    entry = call("band_reentry_delay", data, settings("band_reentry_delay", alt)).dropna()
    expected = [
        last_run(outside[:i]) for i in range(1, len(outside)) if outside[i - 1] and not outside[i]
    ]
    np.testing.assert_array_equal(entry, expected)
    test("deviation_asymmetry", np.mean(d[-n:] * abs(d[-n:])))
    # Confirm a breakout up, a reversal at a lower close and then a retracement.
    m = 10 + 2 * alt
    wave = {"close": pd.Series([10.0] * m + [12.0, 15.0, 7.0, 6.0, 8.0])}
    for name, v in [
        ("swing_leg_duration", 3.0),
        ("swing_retracement_depth", 2 / 9),
        ("swing_extension_ratio", 3.0),
    ]:
        check(name, wave, alt, v)
    test(
        "support_touch_count",
        lambda p: sum(low_price_value[-n:] <= min(low_price_value[-n:]) * (1 + p["tolerance"])),
    )
    wave = {"close": pd.Series([10.0] * n + [12.0, 11.0, 10.0] + [9.0] * (n - 2))}
    for name, idx, v in [
        ("breakout_acceptance", n + 1, 1.0),
        ("level_retest_latency", n + 2, 2.0),
        ("false_breakout_rate", -1, 0.0),
    ]:
        assert call(name, wave, settings(name, alt)).iloc[idx] == v
    test(
        "range_rotation_factor",
        sum(np.sign(np.diff(h)[-n:])) + sum(np.sign(np.diff(low_price_value)[-n:])),
    )
    test("price_level_age", n - 1 - np.argmax(c[-n:]))
    test(
        "congestion_density",
        np.mean((h - low_price_value)[-n:]) / (max(h[-n:]) - min(low_price_value[-n:])),
    )
    lower, upper = min(c[-n - 1 : -1]), max(c[-n - 1 : -1])
    test("price_discovery_ratio", abs(c[-1] - np.clip(c[-1], lower, upper)) / (upper - lower))


@pytest.mark.parametrize("alt", [False, True])
def test_session_and_liquidity(alt):
    data = inputs()
    c, o, h, low_price_value, v = [
        data[k].to_numpy() for k in ("close", "open_", "high", "low", "volume")
    ]
    n = 20 + alt * 2

    def test(name, y):
        check(name, data, alt, y)

    k = 1 + 2 * alt
    test("opening_range", max(h[-3:][:k]) - min(low_price_value[-3:][:k]))
    test(
        "previous_session_levels",
        lambda p: (
            min(low_price_value[-6:-3])
            + (max(h[-6:-3]) - min(low_price_value[-6:-3])) * p["fraction"]
        ),
    )
    test("session_return", c[-1] / o[-3] - 1)
    test("overnight_return", o[-3] / c[-4] - 1)
    gap = o[-3] - c[-4]
    furthest = min(low_price_value[-3:]) if gap > 0 else max(h[-3:])
    test("session_gap_fill", np.clip((o[-3] - furthest) / gap, 0, 1))
    widths = h.reshape(-1, 3).max(axis=1) - low_price_value.reshape(-1, 3).min(axis=1)
    test(
        "session_range_percentile",
        lambda p: widths[-1] / np.quantile(widths[-n - 1 : -1], p["quantile"]),
    )
    test("session_volume_curve", sum(v[-3:]) / np.mean(v[:-3].reshape(-1, 3)[-n:].sum(axis=1)))
    r = np.diff(c) / c[:-1]
    m = 4 + 2 * alt
    test("intraday_seasonality", np.mean(r[-4::-3][:m]))
    idx = data["close"].index[1:].day_of_week
    test("weekday_return_profile", np.mean(r[idx == idx[-1]][-m - 1 : -1]))
    test("hour_of_week_volatility", np.std(r[-22::-21][:m], ddof=1))
    test("session_close_location", (c[-1] - min(low_price_value[-3:])) / widths[-1])
    test("time_to_session_extreme", np.argmax(h[-3:]))
    y = v[-n:]
    price = c[-n:]
    cash = price * y
    test("amihud_illiquidity", np.mean(abs(r[-n:]) / cash))
    test(
        "roll_spread_estimate",
        2 * sqrt(max(0, -np.cov(np.diff(c)[-n:], np.diff(c)[-n - 1 : -1])[0, 1])),
    )

    def spread(j):
        beta = sum(log(h[k] / low_price_value[k]) ** 2 for k in (j - 1, j))
        gamma = log(max(h[j], h[j - 1]) / min(low_price_value[j], low_price_value[j - 1]))
        a = max(0, (sqrt(beta) - gamma) / (sqrt(2) - 1))
        return 2 * (np.exp(a) - 1) / (1 + np.exp(a))

    test("corwin_schultz_spread", np.mean([spread(j) for j in range(-n, 0)]))
    test("high_low_liquidity_ratio", np.mean(y / (h - low_price_value)[-n:]))
    test("zero_return_fraction", np.mean(r[-n:] == 0))
    test("kyle_lambda_proxy", fit(np.diff(c)[-n:], y * np.sign(r[-n:])).slope)
    test("volume_concentration", sum((y / sum(y)) ** 2))
    test("dollar_volume_shock", stats.zscore(np.log(cash), ddof=1)[-1])
    test("turnover_velocity", lambda p: sum(y) / p["float_shares"])
    test("volume_autocorrelation", np.corrcoef(y[:-1], y[1:])[0, 1])
    test("volume_return_lead_lag", np.corrcoef(v[-n - 1 : -1], abs(r[-n:]))[0, 1])
    test("volume_clock_speed", v[-1] / np.mean(v[-n - 1 : -1]))
    test(
        "event_anchored_vwap",
        lambda p: np.average(c[p["anchor"] - 1 :], weights=v[p["anchor"] - 1 :]),
    )
    tr = [max(h[i], c[i - 1]) - min(low_price_value[i], c[i - 1]) for i in range(-n, 0)]
    vwaps = [np.average(c[i - n : i], weights=v[i - n : i]) for i in range(len(c) - n, len(c) + 1)]
    test("vwap_distance_in_atr", (c[-1] - vwaps[-1]) / np.mean(tr))
    test("vwap_crossing_frequency", np.mean(np.diff(np.sign(c[-n - 1 :] - vwaps)) != 0))
    test("vwap_drift", vwaps[-1] / vwaps[-2] - 1)
    order = price.argsort()
    test(
        "vwap_volume_quantiles",
        lambda p: price[order][np.searchsorted(y[order].cumsum(), sum(y) * p["quantile"])],
    )
    bins = 12 + alt
    hist, edges = np.histogram(price, bins=bins, weights=y)
    mid = (edges[:-1] + edges[1:]) / 2
    lo = hi = hist.argmax()
    p = settings("value_area_levels", alt)
    while sum(hist[lo : hi + 1]) < p["coverage"] * sum(hist):
        if hi == len(hist) - 1 or (lo > 0 and hist[lo - 1] >= hist[hi + 1]):
            lo -= 1
        else:
            hi += 1
    test("value_area_levels", edges[hi + 1] - edges[lo])
    prior_hist, e = np.histogram(c[-n - 1 : -1], bins=bins, weights=v[-n - 1 : -1])
    test("point_of_control_shift", mid[hist.argmax()] - (e[:-1] + e[1:])[prior_hist.argmax()] / 2)
    test("profile_entropy", stats.entropy(hist) / log(bins))
    test("high_volume_nodes", mid[hist.argmax()])
    test("low_volume_nodes", mid[hist == min(hist[hist > 0])][0])
    delta = price - vwaps[-1]
    test(
        "volume_at_cost_skew",
        np.average(delta**3, weights=y) / np.average(delta**2, weights=y) ** 1.5,
    )
    early = np.histogram(price[: n // 2], bins=edges, weights=y[: n // 2])[0]
    late = hist - early
    test("profile_overlap", 1 - 0.5 * np.sum(abs(early / early.sum() - late / late.sum())))


@pytest.mark.parametrize("alt", [False, True])
def test_cross_market_reference(alt):
    data = inputs()
    c, b = [data[k].to_numpy() for k in ("close", "benchmark")]
    n = 30 + alt * 2
    r, s = np.diff(c) / c[:-1], np.diff(b) / b[:-1]
    x, y = r[-n:], s[-n:]

    def test(name, v):
        check(name, data, alt, v)

    test("rolling_pearson", stats.pearsonr(x, y).statistic)
    test("rolling_spearman", stats.spearmanr(x, y).statistic)
    test("rolling_kendall", stats.kendalltau(x, y).statistic)
    test("rolling_beta", fit(x, y).slope)
    test("downside_beta", fit(x[y < 0], y[y < 0]).slope)
    test("upside_beta", fit(x[y > 0], y[y > 0]).slope)
    test("rolling_alpha", fit(x, y).intercept)
    test("tracking_error", (x - y).std(ddof=1))
    test("information_ratio", np.mean(x - y) / np.std(x - y, ddof=1))
    test("lead_lag_correlation", np.corrcoef(x, s[-n - 1 : -1])[0, 1])
    q = settings("tail_dependence", alt)["quantile"]
    test("tail_dependence", np.mean(x[y <= np.quantile(y, q)] <= np.quantile(x, q)))
    test("rolling_cosine_similarity", x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))
    ratio = c / b
    test("price_ratio_spread", ratio[-1])
    test("log_price_spread", log(ratio[-1]))
    test("rolling_hedge_ratio", fit(c[-n:], b[-n:]).slope)
    q = settings("kalman_hedge_ratio", alt)["process_noise"]
    var = 1.0
    beta = 0.0
    for a, h in zip(c, b):
        post = 1 / (1 / (var + q) + h * h)
        beta = post * (beta / (var + q) + h * a)
        var = post
    test("kalman_hedge_ratio", beta)
    e = residual(c[-n:], b[-n:])
    test("hedged_spread_zscore", stats.zscore(e, ddof=1)[-1])
    x = e[:-1]
    y = np.diff(e)
    slope = np.linalg.lstsq(x[:, None], y, rcond=None)[0][0]
    test("engle_granger_test", slope * sqrt((x @ x) * (n - 2)) / np.linalg.norm(y - slope * x))
    z = rolling(np.log(ratio), n, lambda a: stats.zscore(a, ddof=1)[-1])
    test("spread_crossing_frequency", np.mean(np.diff(np.sign(z[-n - 1 :])) != 0))
    test("spread_holding_time", last_run(np.sign(z)))
    threshold = settings("spread_divergence_events", alt)["limit"]
    events = (z >= threshold).astype(int) - (z <= -threshold).astype(int)
    expected = np.where(events[1:] != events[:-1], events[1:], 0)
    np.testing.assert_array_equal(
        call("spread_divergence_events", data, settings("spread_divergence_events", alt)).iloc[n:],
        expected,
    )
    test(
        "hedge_ratio_instability",
        np.std(
            [fit(c[j - n : j], b[j - n : j]).slope for j in range(len(c) - n + 1, len(c) + 1)],
            ddof=1,
        ),
    )
    test("relative_strength_line", 100 * ratio[-1] / ratio[-n - 1])
    test("rolling_cointegration_residual", e[-1])
    prices = data["universe"].to_numpy()
    volumes = data["universe_volume"].to_numpy()
    returns = np.diff(prices, axis=0) / prices[:-1]
    net = np.sign(returns).sum(axis=1)
    test("advance_decline_line", sum(net))

    def ema(x, span):
        mean = x[0]
        for v in x:
            mean += 2 / (span + 1) * (v - mean)
            yield mean

    span = 19 + 2 * alt
    osc = np.array(list(ema(net, span))) - np.array(list(ema(net, 2 * span + 1)))
    test("mcclellan_oscillator", osc[-1])
    test("mcclellan_summation_index", sum(osc))
    test(
        "arms_index", np.mean(volumes[-1][returns[-1] < 0]) / np.mean(volumes[-1][returns[-1] > 0])
    )
    n = 20 + 2 * alt
    above = prices[-1] > prices[-n - 1 : -1].max(axis=0)
    below = prices[-1] < prices[-n - 1 : -1].min(axis=0)
    test(
        "new_high_low_index",
        100 * above.sum() / (above | below).sum() if any(above | below) else np.nan,
    )
    test("percent_above_average", 100 * np.mean(prices[-1] > prices[-n:].mean(axis=0)))
    test("breadth_thrust", list(ema((returns > 0).mean(axis=1), 10 + 2 * alt))[-1])
    test("absolute_breadth_index", abs(net[-1]))
    test("cross_sectional_dispersion", np.std(returns[-1], ddof=1))
    test("equal_weight_return", np.mean(returns[-1]))
    trend, participation = np.sign(returns[-n:].sum()), np.sign(sum(net[-n:]))
    test("breadth_divergence", trend if trend * participation < 0 else 0)
    test("median_constituent_return", np.median(returns[-1]))


@pytest.mark.parametrize("length", [20, 22])
def test_half_life_on_known_decay(length):
    # The initial impulse decays by 20% each bar around a nonzero drift.
    returns = 0.001 + 0.04 * 0.8 ** np.arange(length)
    close = pd.Series(np.r_[100, 100 * (1 + returns).cumprod()])
    expected = -log(2) / log(0.8)
    observed = analytics.momentum_half_life(close, length=length)
    assert observed.iloc[:-1].isna().all()
    np.testing.assert_allclose(observed.iloc[-1], expected, atol=1e-9, rtol=0)


def test_constituents_enter_only_after_a_pair_of_observations():
    universe = pd.DataFrame(
        {
            "a": [100.0, 110.0, 99.0],
            "b": [100.0, 120.0, 108.0],
            "c": [100.0, 190.0, 190.0],
            "d": [np.nan, 10.0, 20.0],
        }
    )
    np.testing.assert_allclose(
        analytics.equal_weight_return(universe), [np.nan, 0.4, 0.2], atol=1e-9, rtol=0
    )
    np.testing.assert_allclose(
        analytics.median_constituent_return(universe), [np.nan, 0.2, -0.05], atol=1e-9, rtol=0
    )
    with pytest.raises(ValueError):
        analytics.arms_index(universe, universe[universe.columns[::-1]])


def test_session_and_external_inputs_require_chronological_alignment():
    x = inputs()
    with pytest.raises(ValueError):
        analytics.session_return(x["open_"][::-1], x["close"][::-1])
    with pytest.raises(ValueError):
        analytics.rolling_beta(x["close"], x["benchmark"].iloc[1:])
    with pytest.raises(ValueError):
        analytics.arms_index(x["universe"], x["universe_volume"].iloc[::-1])
