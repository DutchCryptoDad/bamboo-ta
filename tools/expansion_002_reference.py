"""Dense OHLCV scalar references for the 25 pinned Pine studies."""

import json
from math import exp, fsum, isfinite, log, nan, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from tools.validation_pilot import fixture


def market():
    bars = fixture(n=800)
    rng = np.random.default_rng(202612)
    t = np.arange(len(bars))
    c = bars.close + rng.normal(0, 0.85, len(t))
    c.iloc[[120, 310, 560]] += 25
    c.iloc[[200, 400, 690]] -= 25
    bars.close = c
    bars.open = c + rng.normal(0, 1.5, len(t))
    bars.high = np.maximum(c, bars.open) + rng.uniform(0.1, 2, len(t))
    bars.low = np.minimum(c, bars.open) - rng.uniform(0.1, 2, len(t))
    bars.volume = rng.integers(10, 500, len(t)).astype(float)
    return bars


CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_002.json").read_text()
)


def divide(x, y):
    return x / y if y else nan


def window(values, n, fn, *, partial=False):
    for i in range(len(values)):
        data = values[max(0, i + 1 - n) : i + 1]
        if partial:
            data = [v for v in data if isfinite(v)]
        yield fn(data) if data and (partial or len(data) == n) else nan


def mean(data):
    return fsum(data) / len(data)


def std(data):
    center = mean(data)
    return sqrt(mean([(x - center) ** 2 for x in data]))


def weighted(data):
    return fsum(k * x for k, x in enumerate(data, 1)) * 2 / (len(data) * (len(data) + 1))


def hull(x, n):
    fast = window(x, max(1, n // 2), weighted)
    slow = window(x, n, weighted)
    return list(window([2 * a - b for a, b in zip(fast, slow)], int(sqrt(n)), weighted))


def exponential(values, n, wilder=False):
    previous = nan
    seed = []
    for value in values:
        if isfinite(value):
            if isfinite(previous):
                previous += (value - previous) * (1 / n if wilder else 2 / (n + 1))
            else:
                seed.append(value)
                if len(seed) == n:
                    previous = mean(seed)
        yield previous if isfinite(value) or wilder else nan


def oscillator(c, n):
    changes = [b - a for a, b in zip(c, c[1:])]
    gain = exponential([max(x, 0) for x in changes], n, True)
    loss = exponential([max(-x, 0) for x in changes], n, True)
    return [nan] + [
        100 if b <= 1e-10 else 0 if a <= 1e-10 else 100 - 100 / (1 + a / b)
        for a, b in zip(gain, loss)
    ]


def percentile(values, i, n):
    if i < n or not isfinite(values[i]):
        return nan
    return 100 * sum(x <= values[i] for x in values[i - n : i]) / n


def reference(bars, name, alternate=False):
    """Operate on complete positive candles without pandas rolling or Bamboo code."""
    case = CASES[name]
    params = case["alternate" if alternate else "defaults"]
    n, *options = params.values()
    o, h, low_price_value, c, v = (
        bars[k].tolist() for k in ("open", "high", "low", "close", "volume")
    )
    size = len(c)
    indices = range(size)
    prev = [nan] + c[:-1]
    result = []
    if name in ("larry_williams_proxy_index", "volume_range_imbalance"):
        tr = [max(a - b, abs(a - p), abs(b - p)) for a, b, p in zip(h, low_price_value, prev)]
        atr = list(exponential(tr, n, True))

    if name == "swing_failure_pattern":
        (skip,) = options
        for i in indices:
            if i < n:
                result.append((0, 0))
                continue
            top, bottom = max(h[i - n : i]), min(low_price_value[i - n : i])
            result.append(
                (
                    low_price_value[i] < bottom < c[i]
                    and min(low_price_value[i - skip : i]) != bottom,
                    c[i] < top < h[i] and max(h[i - skip : i]) != top,
                )
            )
    elif name == "turtle_soup_extremes":
        (quiet,) = options
        last = -quiet - 1
        for i in indices:
            peak = i >= n - 1 and h[i] == max(h[i - n + 1 : i + 1])
            dip = i >= n - 1 and low_price_value[i] == min(low_price_value[i - n + 1 : i + 1])
            result.append((peak and i - last > quiet, dip and i - last > quiet))
            if peak or dip:
                last = i
    elif name == "filtered_false_breakout":
        (use,) = options
        for i in indices:
            j = i - 2
            if j < n or (use and v[j + 1] <= v[j]):
                result.append((0, 0))
            else:
                result.append(
                    (
                        low_price_value[j] <= min(low_price_value[j - n : j])
                        and low_price_value[j + 1] < low_price_value[j] < c[i],
                        h[j] >= max(h[j - n : j]) and h[j + 1] > h[j] > c[i],
                    )
                )
    elif name == "swing_percentile_lines":
        a = b = nan
        for i in indices:
            if i >= 2 * n:
                span = range(i - 2 * n, i + 1)
                if max(span, key=lambda j: (h[j], j)) == i - n:
                    a = h[i - n]
                if min(span, key=lambda j: (low_price_value[j], -j)) == i - n:
                    b = low_price_value[i - n]
            result.append((a, b, (a + 3 * b) / 4, (a + b) / 2, (3 * a + b) / 4))
    elif name == "rolling_pivot_support_resistance":
        (w,) = options
        pivots = []
        a = b = nan
        for i in indices:
            old_a, old_b = a, b
            a = b = nan
            if i >= n - 1:
                high, low = max(h[i - n + 1 : i + 1]), min(low_price_value[i - n + 1 : i + 1])
                pivots.append((high + low + mean(c[i - n + 1 : i + 1])) / 3)
                a, b = 2 * min(pivots[-w:]) - high, 2 * max(pivots[-w:]) - low
            result.append((a, b, prev[i] < old_a and c[i] > a, prev[i] > old_b and c[i] < b))
    elif name == "monster_breakout_index":
        mid = [(a + b) / 2 for a, b in zip(h, low_price_value)]
        result = [
            (
                0
                if i < n
                else 1
                if c[i] > max(mid[i - n : i])
                else -1
                if c[i] < min(mid[i - n : i])
                else 0,
            )
            for i in indices
        ]
    elif name == "varadi_oscillator":
        values = list(
            window([2 * c[i] / (h[i] + low_price_value[i]) for i in indices], options[0], mean)
        )
        result = [(percentile(values, i, n),) for i in indices]
    elif name == "average_sentiment_oscillator":
        (mode,) = options
        scores = []
        for i in indices:
            measures = []
            if mode != 2:
                measures.append((h[i], low_price_value[i]))
            if mode != 1 and i >= n - 1:
                measures.append(
                    (max(h[i - n + 1 : i + 1]), min(low_price_value[i - n + 1 : i + 1]))
                )
            if mode != 1 and i < n - 1:
                scores.append((nan, nan))
            else:
                scores.append(
                    tuple(
                        mean(
                            [
                                50 * ((a - b) + sign * (c[i] - o[i])) / (a - b or 1)
                                for a, b in measures
                            ]
                        )
                        for sign in (1, -1)
                    )
                )
        result = list(zip(*(window(column, n, mean) for column in zip(*scores))))
    elif name == "larry_williams_proxy_index":
        avg = exponential([a - b for a, b in zip(o, c)], n)
        result = [(50 + 50 * divide(a, b),) for a, b in zip(avg, atr)]
    elif name == "composite_index":
        lag, w, fast, slow = options
        x = oscillator(c, n)
        line = [
            x[i] - x[i - lag] + a if i >= lag else nan for i, a in enumerate(window(x, w, mean))
        ]
        prior = nan
        for a, b, d in zip(line, window(line, fast, mean), window(line, slow, mean)):
            result.append((a, b, d, prior <= 0 and a > d, prior >= 0 and a < d))
            prior = a - d
    elif name == "dahl_oscillator":
        lag, w = options
        averages = list(window(c, n, mean))
        x = [nan] * lag + [a - b for a, b in zip(averages[lag:], averages)]
        relative = [
            divide(a - b, d - b)
            for a, b, d in zip(x, window(x, w, min, partial=True), window(x, w, max, partial=True))
        ]
        result = [(100 * y,) for y in exponential(relative[:size], w)]
    elif name == "extreme_duration":
        upper, lower, count = options
        x = oscillator(c, n)
        for i in indices:
            if i < n + count + 1:
                result.append((0, 0))
            else:
                streak = x[i - count - 1 : i - 1]
                result.append(
                    (
                        max(streak) < lower < x[i - 1] < 50 and low_price_value[i] < o[i - 1],
                        min(streak) > upper > x[i - 1] > 50 and h[i] > o[i - 1],
                    )
                )
    elif name == "price_change_sentiment_index":
        raw = [nan] + [
            min(100, max(0, 50 * (1 + (c[i] - prev[i]) / (h[i] - low_price_value[i]))))
            for i in range(1, size)
        ]
        result = list(zip(window(raw, n, mean)))
    elif name == "per_volume_price_impact":
        result = [
            (log(x) if n else x,) for x in [(a - b) / d for a, b, d in zip(h, low_price_value, v)]
        ]
    elif name == "volume_range_imbalance":
        vm, rm = options
        for i, average in enumerate(window(v, n, mean)):
            width = h[i] - low_price_value[i]
            event = width < rm * atr[i] and v[i] > vm * average
            bull = c[i] >= (h[i] + low_price_value[i]) / 2
            hidden = i > 0 and width < h[i - 1] - low_price_value[i - 1] and v[i] > v[i - 1]
            result.append((event and bull, event and not bull, hidden and not event))
    elif name == "volume_spread_signals":
        upper, lower = options
        for i in indices:
            p = percentile(v, i, n)
            mid = (max(h[i], prev[i]) + min(low_price_value[i], prev[i])) / 2
            result.append(
                (
                    p >= upper and c[i] > mid,
                    p >= upper and c[i] < mid,
                    lower <= p < upper and c[i] > mid,
                    lower <= p < upper and c[i] < mid,
                )
            )
    elif name == "up_down_volume_ratio":
        for i in indices:
            span = range(max(1, i - n + 1), i + 1)
            u = fsum(v[j] for j in span if c[j] > prev[j])
            d = fsum(v[j] for j in span if c[j] < prev[j])
            result.append((divide(u, d) if i + 1 >= n else nan,))
    elif name == "wick_pressure_score":
        x = [(c[i] / low_price_value[i]) / (h[i] / c[i]) for i in indices]
        score = [divide(a, b) for a, b in zip(hull(x, n), window(x, n, std))]
        result = list(zip(score, hull(score, options[0])))
    elif name == "dirty_market_index":
        shadows = [
            (h[i] - max(o[i], c[i]) + min(o[i], c[i]) - low_price_value[i])
            / (h[i] - low_price_value[i])
            for i in indices
        ]
        result = list(zip(window(shadows, n, mean)))
    elif name == "katsanos_congestion_index":
        raw = []
        for i in indices:
            if i + 1 < n:
                raw.append(nan)
            else:
                floor = min(low_price_value[i - n + 1 : i + 1])
                scale = (max(h[i - n + 1 : i + 1]) - floor) / (floor + 0.01) + 1e-6
                raw.append(100 * (c[i] / c[i - n + 1] - 1) / scale)
        result = list(zip(exponential(raw, options[0])))
    elif name == "historical_volatility_differential":
        slow, w = options
        x = [nan] + [log(a / b) for a, b in zip(c[1:], c)]
        diff = [100 * (divide(a, b) - 1) for a, b in zip(window(x, n, std), window(x, slow, std))]
        result = list(zip(window(diff, w, weighted)))
    elif name == "volatility_trigger_index":
        x = [nan] * n + [100 * (a / b - 1) for a, b in zip(c[n:], c)]
        result = list(zip(window(x[:size], n, std)))
    elif name == "gap_size":
        for a, b in zip(o, prev):
            gap = 100 * (1 - b / a) if n else a - b
            hit = round(abs(gap), 9) >= round(options[0], 9)
            result.append((gap, hit, hit and a > b, hit and a < b))
    elif name == "alpha_sutte":
        a = [(x + y) / 2 + x - z for x, y, z in zip(c, prev, low_price_value)]
        b = [(x + y) / 2 + z - x for x, y, z in zip(c, prev, h)]
        for i, (u, d) in enumerate(zip(window(a, n, mean), window(b, n, mean))):
            forecast = nan
            if i >= 4:
                forecast = (
                    prev[i]
                    + sum((c[j] - prev[j]) * c[j] / (c[j] + prev[j]) for j in range(i - 3, i)) / 6
                )
            result.append((forecast, u, d, (forecast + (a[i] + b[i]) / 2) / 2))
    elif name == "time_series_lag_reduction_filter":
        baseline = list(exponential(c, n))
        result = [(x * exp(options[0] * log(x / y)), x) for x, y in zip(baseline, [nan] + baseline)]
    else:
        raise KeyError(name)
    frame = pd.DataFrame(result, columns=case["outputs"], index=bars.index)
    for k in case["signals"]:
        frame[k] = frame[k].astype(int)
    return frame
