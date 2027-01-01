"""Independent array calculations on complete, positive market candles."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools.expansion_004_reference import extreme, lag, window
from tools.expansion_006_reference import deviation, exp, hull, low, strength, wma
from tools.expansion_007_reference import market as base_market

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_008.json").read_text()
)


def market():
    frame = base_market()
    # Volume and price shocks exercise sparse entries on both sides.
    frame.volume = frame.volume.round() + 1
    frame.iloc[145:147] = [[98, 105, 95, 105, 91000], [108, 109, 91, 91, 120000]]
    for i, side in [(560, 1), (760, -1)]:
        frame.iloc[i : i + 45, :4] = [100, 101, 99, 100]
        frame.iloc[i : i + 45, 4] = 1000
        frame.iloc[i + 45] = [100, 201, 1, 100 + 95 * side, 1000000]
    frame.iloc[850:853] = [
        [100, 111, 99, 110, 200],
        [111, 114, 110, 112, 300],
        [110, 111, 97, 98, 100000],
    ]
    frame.iloc[860:863] = [
        [110, 111, 99, 100, 200],
        [98, 99, 95, 97, 300],
        [99, 111, 98, 110, 100000],
    ]
    for i in range(40):
        frame.iloc[900 + i, :4] = [100 + i, 100.95 + i, 99 + i, 100.94 + i]
    frame.iloc[940, :4] = [140, 155, 139, 154.9]
    # Long alternating runs also exercise the 500-bar Hull filter.
    for i in range(960, 1240):
        price = frame.iloc[i, 3]
        side = -1 if i < 1080 else 1
        frame.iloc[i, :3] = [price - side, price + 1.1, price - 1.1]
    # Interior bars and a directional breakout for the longer triangle setting.
    frame.iloc[108:113, :4] = [
        [97, 106, 91, 99],
        [98, 104, 96, 98],
        [99, 103, 97, 100],
        [100, 102, 98, 101],
        [101, 109, 99, 108],
    ]
    return frame


def age(condition):
    indices = np.arange(len(condition), dtype=float)
    last = np.maximum.accumulate(np.where(condition, indices, -1))
    return np.where(last < 0, np.nan, indices - last)


def pivots(x, a, b):
    found = np.full(len(x), np.nan)
    for t in range(a + b, len(x)):
        k = t - b
        if x[k] >= max(x[k - a : k]) and x[k] > max(x[k + 1 : t + 1]):
            found[t] = x[k]
    return found


def held(x):
    positions = np.maximum.accumulate(np.where(np.isfinite(x), np.arange(len(x)), -1))
    return np.where(positions < 0, np.nan, x[positions])


def change(x, n=1):
    return x - lag(x, n)


def above(x):
    x = np.round(x, 9)
    return (x > 0) & (lag(x) <= 0)


def rank_range(x, n, epsilon=0):
    bottom = low(x, n)
    width = extreme(x, n) - bottom
    return (x - bottom) / np.where(width > epsilon, width, np.nan)


def rising(x):
    return x & ~np.r_[False, x[:-1]]


def wild(x, n):
    return exp(x, n, True)


def last_values(event, point, n):
    current = []
    values = []
    for hit, price in zip(event, point):
        if hit:
            current.insert(0, price)
        values.append(current[n] if len(current) > n else np.nan)
    return np.array(values)


def seeded(x, n):
    valid = x[np.isfinite(x)]
    result = np.full(len(x), np.nan)
    if len(valid) >= n:
        first = np.mean(valid[:n])
        result[np.flatnonzero(np.isfinite(x))[n - 1 :]] = exp(np.r_[first, valid[n:]], n)
    return result


def complete_high(x, n):
    return window(x, n, np.max)


def complete_low(x, n):
    return window(x, n, np.min)


def reference(bars, name, alternate=False):
    case = CASES[name]
    config = case["defaults"].copy()
    if alternate:
        config.update(case["alternate"])
    n, *rest = config.values()
    o, h, low_price_value, c, v = (
        bars[key].to_numpy(dtype=float) for key in ["open", "high", "low", "close", "volume"]
    )
    body = c - o
    spread = h - low_price_value
    mid = (h + low_price_value) / 2
    typical = (h + low_price_value + c) / 3
    prev = lag(c)
    tr = np.maximum.reduce([spread, abs(h - prev), abs(low_price_value - prev)])
    fallback = tr.copy()
    fallback[0] = spread[0]

    def atr(period):
        return wild(fallback, period)

    def roc(period):
        return 100 * change(c, period) / lag(c, period)

    with np.errstate(divide="ignore", invalid="ignore"):
        if name == "faith_indicator":
            w = v * 200 / extreme(v, 30)
            x = np.where(
                v > lag(v), w * ((change(h) > 0).astype(float) - (change(low_price_value) < 0)), 0
            )
            a = window(x, n)
            tier = np.searchsorted([0, 10, 20, 40, 60], abs(a))
            result = a, np.where(np.isfinite(a), np.sign(a) * np.array([0, 1, 2, 4, 6, 8])[tier], 0)
        elif name == "amazing_oscillator":
            a = strength(window(mid, 5) - window(mid, 34), n) - 50
            result = a, above(a + 30), above(30 - a)
        elif name == "max_gain_loss":
            a, b = low(low_price_value, n), extreme(h, n)
            result = (
                100 * (h / a - 1),
                100 * (1 - low_price_value / b),
                100 * (1 - a / h),
                100 * (b / low_price_value - 1),
            )
        elif name == "displacement_gap":
            z = deviation(abs(body), n) * rest[0]
            gap = np.where(lag(body) > 0, low_price_value > lag(h, 2), h < lag(low_price_value, 2))
            result = z, (lag(abs(body) - z) > 0) & gap
        elif name in ("liquidity_sweeps", "liquidity_rejection_targets"):
            left, right = (n, rest[0]) if name == "liquidity_sweeps" else (rest[0], rest[0])
            a = held(pivots(h, left, right))
            b = -held(pivots(-low_price_value, left, right))
            buy, sell = (b > low_price_value) & (c > b), (a < h) & (a > c)
            if name == "liquidity_sweeps":
                result = a, b, buy, sell
            else:
                result = (
                    buy,
                    sell,
                    c - low_price_value,
                    h - c,
                    c * (n + 1) - n * low_price_value,
                    c * (n + 1) - n * h,
                )
        elif name == "accelerator_oscillator_plus":
            result = tuple(
                x - smooth(x, rest[1])
                for x in [exp(c, n) - exp(c, rest[0]), window(c, n) - window(c, rest[0])]
                for smooth in (exp, window)
            )
        elif name == "raschke_compass":
            rate = roc(n)
            projection = prev + change(c, n)
            result = (
                rate,
                projection,
                (change(rate) > 0) & (c > projection),
                (change(rate) < 0) & (c < projection),
            )
        elif name == "atr_probability_index":
            period = max(8, n)
            distance = 8.5 * atr(period)
            values = np.ravel(np.column_stack([h, low_price_value]))
            scale = deviation(values, period * 2)[1::2]

            def tail(x):
                z = x / np.sqrt(2)
                poly = np.polynomial.polynomial.polyval(
                    z, [1, 0.278393, 0.230389, 0.000972, 0.078108]
                )
                return 0.5 * (1 - poly ** (-4))

            result = c + distance, c - distance, 100 * (1 - tail(distance / n / scale) - tail(100))
        elif name == "hull_candle_strength":
            a = hull(np.sign(body) * abs(body) / spread, n) * 100
            center = window(a, n)
            d = deviation(a, n) * 2
            result = a, center, center + d, center - d, above(a - center), above(center - a)
        elif name == "short_term_reversals":
            p = (o - low_price_value) / spread
            q = (c - low_price_value) / spread
            edge = n / 100
            result = (
                (p < edge)
                & (q > 1 - edge)
                & (change(h) < 0)
                & (change(low_price_value) < 0)
                & (c > prev),
                (p > 1 - edge)
                & (q < edge)
                & (change(h) > 0)
                & (change(low_price_value) > 0)
                & (c < prev),
            )
        elif name == "triangle_breakout":
            setup = np.logical_and.reduce(
                [extreme(prev, k) < m * low(prev, k) for k, m in [(n, 1.03), (20, 1.07), (40, 1.1)]]
            )
            result = setup, setup & (roc(1) >= 2)
        elif name == "volume_trend_sentiment":
            x = exp(body / v, n)
            y = x - exp(x, n)
            z = y / deviation(y, rest[0]) / 2
            result = z, window(z, rest[1])
        elif name == "hurst_pivot_cycles":
            result = tuple(np.isfinite(pivots(-low_price_value, k, k)) for k in (n, 2 * n, 4 * n))
        elif name == "fractal_leg_ratios":

            def summit(x):
                d = change(x, n)
                return (lag(d, 3 * n) > 0) & (lag(d, 2 * n) > 0) & (lag(d, n) < 0) & (d < 0)

            a, b = summit(h), summit(-low_price_value)
            up = a & (lag(age(a)) > lag(age(b)))
            down = b & (lag(age(b)) > lag(age(a)))
            point = lag(h, 2 * n)
            point = np.where(up, point, lag(low_price_value, 2 * n))
            x, one, two, three, end = (last_values(up | down, point, k) for k in range(4, -1, -1))
            result = tuple(
                abs(q)
                for q in [
                    (two - one) / (x - one),
                    (end - one) / (x - one),
                    (three - two) / (two - one),
                    (end - three) / (three - two),
                ]
            )
        elif name == "volume_per_point":
            value = v / spread
            result = value, window(value, n)
        elif name == "redk_bar_strength":
            high2, low2 = extreme(h, 2), low(low_price_value, 2)
            a = np.where(body < 0, -100, 100)
            b = np.where(c < prev, -100, 100)
            power = np.nan_to_num(abs(body) / spread)
            result = (
                100 * (2 * c - h - low_price_value) / spread,
                a * power,
                a * rank_range(power, n, 1e-9),
                100 * (2 * c - high2 - low2) / (high2 - low2),
                b * abs(change(c)) / (high2 - low2),
                b * rank_range(abs(change(c)), n),
                a * rank_range(fallback, n),
                a * np.nan_to_num(rank_range(v, n)),
            )
        elif name == "rolling_quartiles":
            a, b, d = [
                window(
                    c,
                    n,
                    lambda x, axis: np.apply_along_axis(
                        lambda row: np.interp(k / 100, (np.arange(n) + 0.5) / n, np.sort(row)),
                        axis,
                        x,
                    ),
                )
                for k in [25, 50, 75]
            ]
            result = a, b, d, d - a
        elif name == "velocity_acceleration_jerk":
            a = change(c, n)
            b = change(a, n)
            result = a, b, change(b, n)
        elif name == "extreme_age_cross":

            def elapsed(x):
                return age((x > extreme(lag(x), n)) & (x >= extreme(lag(x, n), n)))

            a, b = elapsed(-low_price_value), elapsed(h)
            result = a, b, above(a - b), above(b - a)
        elif name == "ema_high_cross":
            a = exp(c, n)
            result = a, above(h - a), above(a - h)
        elif name == "volume_body_surge":
            ok = (v > rest[0] * window(v, n)) & (abs(body) > rest[1] * abs(lag(body)))
            result = ok & (c > prev), ok & (c < prev)
        elif name == "rsi_pullback_memory":
            a = strength(h, n)
            result = (
                a,
                above(a - 50) & (age(a >= 80) <= rest[0]),
                above(50 - a) & (age(a <= 20) <= rest[0]),
            )
        elif name == "price_deviation_reversal":
            a = exp((1 - exp(c, n) / c) * 150, rest[0])
            b = window(a, rest[1])
            width = 1.6 * deviation(a, rest[1])
            result = a, b, b + width, b - width
        elif name == "atr_price_distance":
            result = (abs(c - window(c, n)) / atr(rest[0]),)
        elif name == "volume_spread_events":
            d = change(v, n)
            result = (
                (body > 0) & (d < 0),
                (body < 0) & (d < 0),
                (body > 0) & (d > 0) & (c == h),
                (body < 0) & (d > 0) & (c == low_price_value),
            )
        elif name == "vix_spike_reversal":
            a = (1 - low_price_value / extreme(c, n)) * 100
            b = (h / low(c, n) - 1) * 100
            gate = (extreme(a, rest[0]) + extreme(b, rest[0])) / 2
            result = a, b, gate, above(gate - a), above(gate - b)
        elif name == "dual_bollinger_average":
            result = tuple(window(c, n) + deviation(c, n) * k for k in [0, 0.5, -0.5, 1, -1])
        elif name == "exhaustion_rebound":
            scale = np.nan_to_num(window(atr(n), rest[0]))
            total = lag(
                np.nan_to_num(complete_high(low_price_value - scale * 2, 13))
                + np.nan_to_num(complete_low(low_price_value + scale * 2, 50))
            )
            line = np.nan_to_num(
                np.nan_to_num(window(np.nan_to_num(total) * 0.264, rest[1])) + lag(scale) / 2
            )
            result = line, line * 0.86
        elif name == "volume_spike_rsi":
            a = strength(c, n)
            ok = v > rest[0] * window(v, n)
            result = a, ok & (a <= 25) & (lag(a) > 25), ok & (a >= 75) & (lag(a) < 75)
        elif name == "engulfing_sweeps":
            result = (
                (low_price_value < low(lag(low_price_value), n)) & (c > lag(o)),
                (h > extreme(lag(h), n)) & (c < lag(o)),
            )
        elif name == "dual_rsi_smoother":
            result = tuple(
                np.clip((window(strength(c, i), j) - 50) * k + 50, 0, 100)
                for i, j, k in [(n, 6, 1.25), (rest[0], 13, 1.3)]
            )
        elif name == "three_bar_triangle":
            inside = np.logical_and.reduce(
                [
                    (lag(h, j) < lag(h, n)) & (lag(low_price_value, j) > lag(low_price_value, n))
                    for j in range(1, n)
                ]
            )
            result = (
                inside & (body > 0) & (c > lag(h)),
                inside & (body < 0) & (c < lag(low_price_value)),
            )
        elif name == "jim_berg_volatility":
            width = 2 * atr(n)
            result = (
                low(low_price_value, rest[0]) + width,
                extreme(h, rest[0]) - width,
                extreme(c - width, 15),
                exp(h, 13) + width,
            )
        elif name == "atr_caterpillar":
            result = tuple(window(c, n) + k * atr(n) for k in [0, 1, -1, 2, -2])
        elif name == "range_spike_ladder":
            result = tuple(
                window((mid * 2 + o + c) / 4, n * k) + m * window(tr, n * k)
                for k, m in [(3, 3.2), (3, -3.2), (4, 4), (4, -4)]
            )
        elif name == "heikin_pivot_trail":
            price = (o + h + low_price_value + c) / 4
            start = [(o[0] + c[0]) / 2]
            for a in price[:-1]:
                start.append((a + start[-1]) / 2)
            diff = price - start
            top = held(np.where((lag(diff) > 0) & (diff < 0), complete_high(h, n), np.nan))
            floor = held(
                np.where((lag(diff) < 0) & (diff > 0), complete_low(low_price_value, n), np.nan)
            )
            stops = [0.0]
            for i in range(1, len(c)):
                stops.append(
                    top[i - 1] if c[i] < stops[-1] else floor[i - 1] if c[i] > stops[-1] else 0.0
                )
            result = top, floor, np.where(np.array(stops) <= 0, lag(np.array(stops)), stops)
        elif name == "effective_velocity":
            result = (exp(exp(change(c), n), rest[0]),)
        elif name == "volume_reversals":
            active = (lag(v) > v) & (v > lag(v, 2))
            result = tuple(
                active & (side * body > 0) & (extreme(lag(body * side), n) < 0) for side in [1, -1]
            )
        elif name == "trend_sentiment":
            result = (window(window(c > prev, n), rest[0]),)
        elif name == "z_trend_channel":
            m, d = window(typical, n), deviation(typical, n)
            z = seeded((typical - m) / d, rest[0])
            slope = seeded(change(z), 20)
            result = (
                m + 2 * d,
                m - 2 * d,
                z,
                above(z + 2) & (slope > -0.1),
                above(2 - z) & (slope < 0.1),
            )
        elif name == "cyclic_exhaustion":

            def flags(side, period):
                count = 0
                marks = []
                for move in change(c, 4):
                    count = count + 1 if move * side > 0 else 0
                    marks.append(count == period)
                    if count == period:
                        count = 0
                return marks

            result = tuple(flags(side, k) for k in [n, rest[0]] for side in [-1, 1])
        elif name == "log_wilder_shift":
            result = (lag(change(np.log(wild(c, n)), 3)),)
        elif name == "support_resistance_trail":
            down, up = [], []
            side = []
            for j in range(len(c)):
                if low_price_value[j] <= min(low_price_value[max(0, j - n + 1) : j + 1]):
                    bottom = low_price_value[j]
                if h[j] >= max(h[max(0, j - n + 1) : j + 1]):
                    top = h[j]
                side.append(1 if not j or c[j] > up[-1] else -1 if c[j] < down[-1] else side[-1])
                down.append(max(down[-1], bottom) if j and prev[j] > down[-1] else bottom)
                up.append(min(up[-1], top) if j and prev[j] < up[-1] else top)
            result = down, up, side, np.where(np.array(side) > 0, down, up)
        elif name == "volume_pump_wave":
            wave = 0.5 * (1 + v / deviation(v, n))
            limit = 3 * deviation(wave, n)
            flag = above(wave - limit)
            result = wave, limit, flag, flag & (body > 0), flag & (body < 0)
        elif name == "rolling_sharpe_oscillator":
            logs = np.log(c / prev)
            value = window(logs, n) * np.sqrt(365) / deviation(logs, n)
            result = value, seeded(value, rest[0])
        elif name == "volume_climax":
            result = (
                (2 * abs(body) >= spread)
                & (spread >= 2 * atr(n))
                & (v > 2 * lag(v, 3))
                & (spread > 2 * lag(spread)),
            )
        elif name == "wilder_weighted_channel":
            a, b = wma(h, n), wma(low_price_value, n)
            d = atr(rest[0])
            result = a + 2 * d, b - 2 * d, a + 2.5 * d, b - 2.5 * d
        elif name == "directional_sentiment_line":
            a, b = window(h, n), window(low_price_value, n)
            result = a, b, c > extreme(a, n), c < low(b, n)
        elif name == "donchian_wicks":
            a = extreme(np.nan_to_num(held(np.where(body > 0, h, np.nan))), n)
            b = low(np.nan_to_num(held(np.where(body < 0, low_price_value, np.nan))), n)
            result = a, b, h > a, low_price_value < b
        elif name == "volume_star_reversal":
            pos = (c - low_price_value) / spread
            size = abs(body) / spread
            ok = (
                (v > window(v, n))
                & (v > lag(v))
                & (v > lag(v, 2))
                & (lag(size, 2) > 0.5)
                & (lag(size) < 0.3)
            )
            result = tuple(
                ok
                & ((lag(pos, 2) - 0.5) * k < -0.1)
                & ((pos - 0.5) * k > 0.1)
                & (lag(change(h)) * k < 0)
                & (lag(change(low_price_value)) * k < 0)
                & ((c - lag(mid, 2)) * k > 0)
                for k in [1, -1]
            )
        elif name == "centered_candles":
            result = tuple(window(x - mid, n) for x in [h, low_price_value, c])
        elif name == "closing_volume_filter":
            bound = 0.2 * atr(n)
            valid = (v > 0) & (
                (v >= 1.5 * window(v, 50))
                | (v >= 1.5 * window(v, 20))
                | (v >= 1.5 * window(lag(v), 3))
            )
            result = (
                np.maximum(abs(change(c)), abs(lag(change(c)))) <= bound,
                valid & ((c > prev) | (c >= h - spread / 4)),
            )
        elif name == "elder_impulse_snapshot":

            def hist(k):
                gap = exp(c, 12 * k) - exp(c, 26 * k)
                return gap - exp(gap, 9 * k)

            slopes = np.array([change(x) for x in (exp(c, n), exp(c, n * 5), hist(1), hist(5))])
            result = (slopes > 0).all(axis=0), (slopes < 0).all(axis=0)
        elif name == "candle_range_reversal":
            result = (
                (lag(body, n) < 0) & (change(low_price_value, n) < 0) & (change(c, n) > 0),
                (lag(body, n) > 0) & (change(h, n) > 0) & (change(c, n) < 0),
            )
        elif name == "volume_momentum_index":
            d = change(c, n)
            scaled = d / np.maximum(seeded(abs(d), n), 1e-7)
            direction = np.where(c > prev, 1, np.where(c < prev, -1, 0))
            adjusted = 1 + 0.75 * direction * v / (np.maximum(seeded(v, n), 1e-7) + v)
            a = seeded(scaled * adjusted, rest[0])
            x = 100 * a / np.maximum(complete_high(abs(a), rest[1]), 1e-7)
            value = seeded(seeded(x, rest[0]), rest[0])
            result = value, seeded(value, 9)
        elif name == "roc_candles":
            result = tuple(change(x, n) * 100 / lag(x, n) for x in (o, h, low_price_value, c))
        elif name == "donchian_percent":
            pos = rank_range(c, n) * 100
            result = pos, window(pos, rest[0]), window(pos, 13)
        elif name == "pivot_ema_separation":
            a, b, d = [exp(typical, k) for k in (n, 13, rest[0])]
            result = (((a - d) + (b - d) + (a - b)) * 5 / typical,)
        elif name == "consecutive_gap_displacement":
            result = tuple(
                (lag(a, n) > lag(b, n + 2)) & (lag(a, n + 1) > lag(b, n + 3))
                for a, b in [(low_price_value, h), (-h, -low_price_value)]
            )
        elif name == "true_range_quarter_channel":
            m, d = window(c, rest[0]), atr(n)
            result = m + d, m - d, c > m + d / 2, c < m - d / 2
        elif name == "stopping_volume":
            ok = (v > 1.49 * window(v, n)) & (body > 0)
            result = ok & (body < 0.3 * (o - low_price_value)), ok & (body < 0.3 * (h - c))
        elif name == "bermaui_bands":
            a = window(c, n)
            result = a, 1 - rank_range(deviation(a, n), n)
        elif name == "popgun_pattern":
            result = (
                (lag(h, n) <= np.minimum(h, lag(h, n + 1)))
                & (
                    lag(low_price_value, n)
                    >= np.maximum(low_price_value, lag(low_price_value, n + 1))
                ),
            )
        elif name == "body_swing_oscillator":
            x = exp(body, n)
            d = exp(abs(x), 10 * n)
            result = x, -d, d
        elif name == "triple_momentum":
            x = sum(roc(i) for i in [n, *rest])
            result = x, above(x - 4), above(-1 - x)
        elif name == "pipe_reversals":
            large = (tr > window(tr, n)) | (lag(tr) > window(tr, n))

            def pipes(side, edge, k):
                zone = (mid - window(mid, k)) * side < 0
                paired = (side * (lag(edge + side * spread) - edge) > 0.2 * spread) & (
                    spread > 0.4 * lag(spread)
                )
                setup = (
                    large
                    & zone
                    & (lag(zone) == 1)
                    & paired
                    & (abs(change(edge) / edge) <= 0.05)
                    & (side * body > 0)
                )
                return rising(setup)

            result = (
                (lag(pipes(1, low_price_value, 10)) == 1) & (c > lag(h)) & (c > o),
                (lag(pipes(-1, h, n)) == 1) & (c < lag(low_price_value)) & (c < o),
            )
        elif name == "predictive_weighted_average":
            x = wma((o + h + low_price_value + c) / 4, n)
            a = 2 * x - wma(x, n)
            trigger = (4 * a + 3 * lag(a) + 2 * lag(a, 2) + a) / 10
            active = (a > trigger) & (change(a) > 0)
            result = (
                a,
                trigger,
                np.maximum(a, trigger),
                rising(active),
                ~active & (lag(active) == 1),
            )
        elif name == "intrabar_excursions":
            a = np.where(h > prev, 100 * (h / prev - 1), 0)
            b = np.where(low_price_value < prev, 100 * (low_price_value / prev - 1), 0)
            result = a, b, a >= n, b <= -n
        elif name == "long_short_momentum":
            result = change(c, n), change(c, rest[0]), lag(c, rest[0]) - lag(c, n)
        elif name == "nested_rsi":
            a = strength(c, n)
            b = strength(a, n)
            result = a, b, strength(b, n)
        elif name == "true_range_momentum_volume":
            a = change(c, n) * 1000 / (window(tr, n) * window(v, n))
            result = a, window(a, rest[0])
        elif name == "exponential_deviation_width":
            a = exp(c, n)
            result = (4 * exp(abs(c - a), n) / a,)
        elif name == "momentum_burst":
            x = roc(1)
            y = window(c, 7)
            z = window(c, n)
            result = (
                (x >= rest[0]) & (v > lag(v)),
                (x <= -rest[0]) & (v > lag(v)),
                y > z * 1.05,
                y < z * 0.95,
            )
        elif name == "kijun_oscillator":
            x = extreme(h, n) + low(low_price_value, n)
            result = ((2 * c - x) / (2 * c + x),)
        elif name == "pi_cycle_zscore":
            a = exp(c, rest[0]) / exp(c, rest[1])
            result = (np.clip((a - window(a, n)) / deviation(a, n), -2.99, 2.99),)
        elif name == "flow_weighted_volume_oscillator":
            scaled = (
                (v - complete_low(v, n)) * 100 / (complete_high(v, n) - complete_low(v, n) + 1e-10)
            )
            a = seeded(np.where(body > 0, scaled, -scaled), rest[0])
            result = a, seeded(a - (complete_high(a, n) + complete_low(a, n)) / 2, rest[1])
        elif name == "atr_momentum":
            a, b = atr(n), atr(rest[0])
            result = a, b, a > b
        elif name == "jkk_ranging_filter":
            a = abs(exp(c, n) - exp(c, rest[0]))
            b = atr(rest[1])
            result = a, b, a / b
        elif name == "price_acceleration_convergence":
            a = c
            for _ in range(3):
                a = strength(a, n)
            x, y = [wild(a, k) - 50 for k in rest]
            result = x, y, 2 * (x - y)
        elif name == "volume_volatility_strength":
            result = ((c - exp(c, n)) * v / (atr(n) * exp(v, n)),)
        elif name == "range_strength_oscillator":
            a = window(change(c, rest[0]), n, np.sum) / window(spread, n, np.sum)
            result = a, window(a, rest[1])
        elif name == "candle_spread_oscillator":
            a = hull(body / spread, n)
            result = a, above(a), above(-a)
        elif name == "waters_williams_accumulation":
            a = 50 * (1 + body / spread)
            result = a, window(a, n)
        elif name == "normalized_ema_cycle":
            d = seeded(c, rest[0]) - seeded(c, rest[1])
            width = complete_high(lag(d), n) - complete_low(lag(d), n)
            x = 100 * (d - complete_low(lag(d), n)) / np.where(width == 0, np.nan, width)
            price = o + x / 100
            slope = change(hull(x, 3))
            result = (
                x,
                ((above(x - 25) & (change(d) > 0)) | (above(c - price) & (change(price) > 0)))
                & (slope >= 0),
                ((above(75 - x) & (change(d) < 0)) | (above(price - c) & (change(price) < 0)))
                & (slope < 0),
            )
        elif name == "volatility_zscore":
            x = atr(rest[0])
            result = (np.nan_to_num((x - window(x, n)) / deviation(x, n)),)
        elif name == "laguerre_filter":
            stages = np.zeros(4)
            values = []
            for x in mid:
                prior = stages.copy()
                stages[0] = x + 0.2 * (prior[0] - x)
                for i, k in enumerate([0.8, 0.8, 0.9], 1):
                    stages[i] = prior[i - 1] + k * (prior[i] - stages[i - 1])
                values.append(np.average(stages, weights=[1, n, n, 1]))
            result = (values,)
        elif name == "trend_shift_events":
            a = strength(c, 15)
            k = window(rank_range(a, 15, 1e-9) * 100, 3)
            d = window(k, 3)

            def joined(side, level):
                gap = above(side * (k - d))
                zone = above(side * (k - level)) | above(side * (d - level))
                events = [gap, zone, above(side * (a - level)), v > window(v, 20)]
                return rising(np.logical_and.reduce([age(e) <= n for e in events]))

            result = joined(1, 20), joined(-1, 80)
        elif name in ("pivot_structure_events", "confirmed_pivot_breakout"):
            a, b = held(pivots(h, n, n)), -held(pivots(-low_price_value, n, n))
            if name == "pivot_structure_events":
                result = change(a) > 0, change(a) < 0, change(b) > 0, change(b) < 0
            else:
                result = a, b, above(c - a), above(b - c)
        elif name == "dual_volume_rma_bands":
            a, b = [wild(v * typical, k) / wild(v, k) for k in [n, rest[0]]]
            width = 2 * atr(rest[1])
            result = a, b, (a + b) / 2 + width, (a + b) / 2 - width
        elif name == "hull_swing_points":
            x, y = hull(h, n), hull(low_price_value, n)
            a, b = extreme(x, rest[0]), low(y, rest[0])
            result = a, b, a == x, b == y
        elif name == "volume_spike_direction":
            x = v / extreme(v, n) * 80
            a = x - exp(x, 21)
            flag = (a > 0) & (2 * a >= extreme(a, n))
            result = a, flag & (body > 0), flag & (body < 0)
        elif name == "volume_exhaustion":
            x = hull(v, n)
            d = x - hull(x, n)
            y = d * 100 / exp(extreme(d, n) - low(d, n), n)
            result = (np.where((y > 0) & np.isfinite(y), y, 0),)
        elif name == "redk_williams_channel":
            x = (extreme(h, n) + low(low_price_value, n)) / 2
            y = atr(rest[0]) * 2.236
            result = x, x + y, x - y
        elif name == "median_deviation_channel":
            x = window(c, n, lambda block, axis: np.sort(block, axis=axis)[:, (n - 1) // 2])
            d = window(
                c,
                n,
                lambda block, axis: abs(block - block.mean(axis=axis, keepdims=True)).mean(
                    axis=axis
                ),
            )
            result = x, x + d, x - d
        elif name == "market_forecast_cluster":

            def stochastic(k, j):
                return window(
                    100 * (c - low(low_price_value, k)) / (extreme(h, k) - low(low_price_value, k)),
                    j,
                )

            a, b = stochastic(n, 5), stochastic(3, 2)
            d = (
                100
                * (c - np.minimum(low_price_value, lag(low_price_value)))
                / (extreme(h, 4) - complete_low(low_price_value, 4))
            )
            result = a, b, d, np.maximum.reduce([a, b, d]) <= 20, np.minimum.reduce([a, b, d]) >= 80
        elif name == "adaptive_super_smoother":
            sigma = deviation(change(c), n)
            mean = window(sigma, n)
            factor = np.nan_to_num(np.clip((sigma / mean - 0.25) / 1.5, 0, 1))
            alpha = 2 / (51 - 36 * factor)
            a, b = [c[0]], [c[0]]
            r = 1.414 * np.pi / 3
            k = 2 * np.exp(-r) * np.cos(r)
            m = -np.exp(-2 * r)
            for i in range(1, len(c)):
                a.append(alpha[i] * c[i] + (1 - alpha[i]) * a[-1])
                b.append(a[-1] if i < 2 else (1 - k - m) * sum(a[-2:]) / 2 + k * b[-1] + m * b[-2])
            efficiency = np.nan_to_num(abs(change(c, 10)) / window(abs(change(c)), 10, np.sum))
            result = a, b, np.array(b) + (0.3 + 0.7 * efficiency) * (np.array(a) - b)
        elif name == "guppy_group_oscillator":
            x, y = [
                np.mean([exp(c, k) for k in periods], axis=0)
                for periods in [[n, 5, 8, 10, 15], [30, 35, 40, 50, rest[0]]]
            ]
            result = x, y, 100 * (x - y) / c
        elif name == "turbulence_alignment":
            x, y, z = [window(c, k * n) for k in (1, 3, 6)]
            result = x, y, z, (x > y) & (y > z), (x < y) & (y < z)
        else:
            raise KeyError(name)
    return pd.DataFrame(dict(zip(case["outputs"], result, strict=True)), index=bars.index)
