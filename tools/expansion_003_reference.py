"""Independent dense, positive OHLCV references. No runtime indicator imports."""

from pathlib import Path
import json

import numpy as np
from numpy import exp, log, maximum, minimum, sqrt, where as choose
import pandas as pd

from tools import expansion_002_reference as scalar

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_003.json").read_text()
)
missing = np.nan


def lag(x, n=1):
    return np.r_[np.full(min(len(x), n), np.nan), x[: max(0, len(x) - n)]]


def prior(x):
    return np.r_[False, x[:-1]]


def up(x):
    return (np.round(x, 9) > 0) & (np.round(lag(x), 9) <= 0)


def down(x):
    return up(-x)


def nz(x, value):
    return choose(np.isnan(x), value, x)


def top(x, n):
    return np.array(list(scalar.window(x.tolist(), n, max, partial=True)))


def bot(x, n):
    return -top(-x, n)


def sma(x, n):
    return np.array(list(scalar.window(x.tolist(), n, scalar.mean)))


def dev(x, n):
    return np.array(list(scalar.window(x.tolist(), n, scalar.std)))


def wma(x, n):
    return np.array(list(scalar.window(x.tolist(), n, scalar.weighted)))


def hma(x, n):
    return np.array(scalar.hull(x.tolist(), n))


def ema(x, n):
    return np.array(list(scalar.exponential(x, n)))


def rma(x, n):
    return np.array(list(scalar.exponential(x, n, True)))


def rsi(x, n):
    return np.array(scalar.oscillator(x.tolist(), n))


def rank(x, n):
    return np.array([scalar.percentile(x, i, n) for i in range(len(x))])


def slope(x, n):
    grid = np.column_stack((np.arange(n), np.ones(n)))
    weights = np.linalg.pinv(grid)[0]
    return np.array(list(scalar.window(x.tolist(), n, lambda seq: weights @ seq)))


def quantile(x, n, p):
    def interpolate(window):
        values = sorted(window)
        pos = (n - 1) * p / 100
        k = int(pos)
        return values[k] + (pos - k) * (values[min(k + 1, n - 1)] - values[k])

    return np.array(
        list(
            scalar.window(
                x.tolist(), n, lambda seq: interpolate(seq) if np.isfinite(seq).all() else np.nan
            )
        )
    )


def average(x, n, kind):
    return {"rma": rma, "sma": sma, "wma": wma, "ema": ema}[kind](x, n)


def source(c, v, kind):
    return {"price": c, "volume": v, "product": c * v}[kind]


def step(scale, length):
    return length if scale else 1


def annual(enabled, periods):
    return sqrt(periods) if enabled else 1


def count(x):
    return np.cumsum(x)


def hyper(x):
    return 2 / (1 + exp(-2 * x)) - 1


def peak(x):
    return np.fmax.accumulate(x)


def since(mask):
    result = np.full(len(mask), np.nan)
    for i, hit in enumerate(mask):
        result[i] = 0 if hit else result[i - 1] + 1
    return result


def carry(x):
    result = x.copy()
    for i in range(1, len(x)):
        if np.isnan(x[i]):
            result[i] = result[i - 1]
    return result


def turn(x, left, right):
    result = np.full(len(x), np.nan)
    for i in range(left + right, len(x)):
        if np.argmax(x[i - left - right : i + 1][::-1]) == right:
            result[i] = x[i - right]
    return result


def compare(h, low_price_value, left, right):
    def side(x):
        levels = np.full(len(h), np.nan)
        signs = np.zeros(len(h))
        events = []
        for i, value in enumerate(x):
            if value > 0:
                events.append(value)
            if events:
                levels[i] = events[-1]
            if len(events) >= 2:
                signs[i] = np.sign(events[-1] - events[-2])
        return levels, signs

    a, b = side(turn(h, left, right))
    c, d = side(-turn(-low_price_value, left, right))
    return a, c, b, d


def hierarchy(h, low_price_value, width):
    def side(values):
        rows = np.zeros((3, len(values)))
        levels = [[], []]
        for i in range(width, len(values)):
            seq = values[i - width : i]
            mid = width // 2
            if (np.diff(seq[: mid + 1]) > 0).all() and (np.diff(seq[mid:]) < 0).all():
                rows[0, i] = 1
                levels[0].append(seq[mid])
                for n, events in enumerate(levels):
                    if len(events) > 2 and max(events[-1], events[-3]) < events[-2]:
                        rows[n + 1, i] = 1
                        if n == 0:
                            levels[1].append(events[-2])
        return rows

    return (*side(h), *side(-low_price_value))


def track(h, low_price_value, c, atr, bulls, bears, target, failure, limit):
    rows = np.zeros((8, len(c)))
    available = 0
    for i in np.flatnonzero(bulls | bears):
        if i < available or not atr[i] > 0:
            continue
        side = 1 if bulls[i] else -1
        rows[4 if side > 0 else 5, i] = 1
        end = min(i + limit + 1, len(c))
        good = (h if side > 0 else low_price_value)[i + 1 : end]
        bad = (low_price_value if side > 0 else h)[i + 1 : end]
        available = len(c)
        for k, (g, b) in enumerate(zip(good, bad), 1):
            if side * (c[i] - b) / atr[i] >= failure:
                result = 2
            elif side * (g - c[i]) / atr[i] >= target:
                result = 1
                rows[6 if side > 0 else 7, i + k] = 1
            elif k == limit:
                result = 3
            else:
                continue
            available = i + k
            rows[result, available] = 1
            break
        rows[0, i:available] = side
    rows[4:] = rows[4:].cumsum(axis=1)
    return tuple(rows)


def reference(bars, name, alternate=False):
    case = CASES[name]
    values = dict(case["defaults"])
    if alternate:
        values.update(case["alternate"])
    o, h, low_price_value, c, v = (
        bars[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume")
    )

    def atr(n):
        return rma(
            maximum(h, nz(lag(c), h)) - minimum(low_price_value, nz(lag(c), low_price_value)), n
        )

    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if name == "demarker":
            length = values["length"]
            u = sma(choose(h > lag(h), h - lag(h), 0), length)
            d = sma(
                choose(
                    low_price_value < lag(low_price_value),
                    lag(low_price_value) - low_price_value,
                    0,
                ),
                length,
            )
            out = u / (u + d)
        elif name == "momentum_pinball":
            roc_length = values["roc_length"]
            length = values["length"]
            x = rsi(100 * (c / lag(c, roc_length) - 1), length)
            out = (x, x < 30, x > 70)
        elif name == "polychromatic_momentum":
            length = values["length"]
            smoothing = values["smoothing"]
            m = c - lag(c, length)
            out = sma(((length - 1) * m + lag(m, length)) / length, smoothing)
        elif name == "ravi_fx_fisher":
            fast = values["fast"]
            slow = values["slow"]
            a = wma(c, slow)
            b = (wma(c, fast) / a - 1) * 100 * atr(fast) / atr(slow)
            out = hyper(b)
        elif name == "bounded_slope":
            lookback = values["lookback"]
            length = values["length"]
            out = rsi((c - lag(c, lookback)) / lookback, length)
        elif name == "momentum_score":
            first = values["first"]
            second = values["second"]
            third = values["third"]
            fourth = values["fourth"]
            w1 = values["w1"]
            w2 = values["w2"]
            w3 = values["w3"]
            w4 = values["w4"]
            out = 100 * (
                w1 * (c / lag(c, first) - 1)
                + w2 * (c / lag(c, second) - 1)
                + w3 * (c / lag(c, third) - 1)
                + w4 * (c / lag(c, fourth) - 1)
            )
        elif name == "price_acceleration_momentum":
            length = values["length"]
            smoothing = values["smoothing"]
            mode = values["mode"]
            x = rsi(rsi(rsi(c, length), length), length)
            out = average(x, smoothing, mode) - 50
        elif name == "elemental_force":
            length = values["length"]
            a = (h + low_price_value) / 2
            b = bot(low_price_value, 2)
            out = sma(
                (abs(c - lag(c)) + abs(a - lag(a))) * ((c - b) / (top(h, 2) - b) - 0.5), length
            )
        elif name == "denoised_momentum":
            length = values["length"]
            x = (
                ema((h + low_price_value + c) / 3, 5) + (h + low_price_value) / 2 + (c + lag(c)) / 2
            ) / 3
            out = (
                100 * log(x / lag(x, length)),
                100 * log(x / lag(x)),
                sma(c, length),
                sma(x, length),
                x,
            )
        elif name == "filtered_momentum":
            length = values["length"]
            window = values["window"]
            deviations = values["deviations"]
            x = 100 * c / lag(c, length)
            m = sma(x, window)
            d = dev(x, window) * deviations
            out = (m + d - x, x - (m - d))
        elif name == "momentum_acceleration":
            length = values["length"]
            mode = values["mode"]
            scale = values["scale"]
            x = source(c, v, mode)
            d = step(scale, length)
            speed = (x - lag(x, length)) / d
            out = (speed, (speed - lag(speed, length)) / d)
        elif name == "standardized_ma_difference":
            fast = values["fast"]
            slow = values["slow"]
            lookback = values["lookback"]
            smoothing = values["smoothing"]
            x = (ema(c, fast) - ema(c, slow)) / c * 100
            y = rank(x, lookback)
            out = (x, y, ema(y, smoothing))
        elif name == "lbr_three_ten":
            length = values["length"]
            x = sma(c, 3) - sma(c, 10)
            out = (x, sma(x, length))
        elif name == "exceptional_volume_spike":
            lookback = values["lookback"]
            length = values["length"]
            threshold = values["threshold"]
            spike = v / sma(v, lookback) > threshold
            delta = ema(choose(spike, v, 0), length) - ema(choose(spike, 0, v), length)
            out = (
                top(h, lookback),
                bot(low_price_value, lookback),
                ema(c, length),
                spike,
                up(delta),
                down(delta),
            )
        elif name == "extreme_volumes":
            length = values["length"]
            threshold = values["threshold"]
            x = v / sma(v, length)
            hit = x >= threshold
            out = (x, hit, count(hit))
        elif name == "hybrid_volume_spread":
            length = values["length"]
            smoothing = values["smoothing"]
            x = v / lag(v)
            y = x * ema(c, length) - x * ema(o, length)
            z = ema(y, smoothing)
            out = (y, z, up(y), down(y), up(z), down(z))
        elif name == "supply_demand_volume":
            length = values["length"]
            smoothing = values["smoothing"]
            a = h - low_price_value
            b = a - abs(c - o)
            x = v * choose(a > 0, choose(c >= o, a, b) / (a + b), 0.5)
            buy = wma(wma(x, length), smoothing)
            sell = wma(wma(v - x, length), smoothing)
            out = (buy, sell, buy - sell)
        elif name == "volume_supported_regression":
            fast = values["fast"]
            slow = values["slow"]
            a = h - maximum(c, o) + minimum(c, o) - low_price_value
            b = abs(c - o)
            x = v * nz(0.5 * (a + choose(c >= o, 2 * b, 0)) / (a + b), 0.5)
            y = v * nz(0.5 * (a + choose(c < o, 2 * b, 0)) / (a + b), 0.5)
            out = (
                slope(c, fast) * fast,
                slope(c, slow) * slow,
                slope(x, fast),
                slope(y, fast),
                slope(x, slow),
                slope(y, slow),
            )
        elif name == "volume_momentum":
            length = values["length"]
            window = values["window"]
            percentile = values["percentile"]
            weight = values["weight"]
            smoothing = values["smoothing"]
            x = choose(c > o, v, -v) / sma(v, length)
            y = ema(wma(quantile(x, window, percentile), weight), smoothing)
            out = (y, up(y), down(y))
        elif name == "linearity_finder":
            length = values["length"]
            mixing = values["mixing"]
            a = sma(v, length)
            b = dev(c, length)
            out = (
                100 * (a - bot(a, mixing)) / (top(a, mixing) - bot(a, mixing)),
                100 * (b - bot(b, mixing)) / (top(b, mixing) - bot(b, mixing)),
            )
        elif name == "double_volume_oscillator":
            fast = values["fast"]
            slow = values["slow"]
            fast2 = values["fast2"]
            slow2 = values["slow2"]
            out = (ema(v, fast) - ema(v, slow), ema(v, fast2) - ema(v, slow2))
        elif name == "dynamic_money_flow":
            length = values["length"]
            a = maximum(h, lag(c))
            b = minimum(low_price_value, lag(c))
            tr = a - b
            x = choose(tr == 0, 0, (c - lag(c)) / tr)
            y = choose(tr == 0, 0, v * (1 - abs(x)) * (c - b + (c - a)) / tr)
            out = rma(y + v * x, length) / rma(v, length)
        elif name == "breakout_volume":
            length = values["length"]
            x = lag(top(v, length))
            out = (x, v > x)
        elif name == "price_volume_coherence":
            length = values["length"]
            equilibrium = values["equilibrium"]
            a = sma(h - low_price_value, length)
            b = sma(v, length)
            x = choose(a > 0, (h - low_price_value) / a, 1)
            y = choose(b > 0, v / b, 1)
            z = choose(y > 0, x / y, 1)
            out = ((z - equilibrium) * 100, z > 1.5, z < 0.7)
        elif name == "fear_greed_oscillator":
            length = values["length"]
            fast = values["fast"]
            slow = values["slow"]
            signal = values["signal"]
            volume_length = values["volume_length"]
            w_atr = values["w_atr"]
            w_macd = values["w_macd"]
            w_rsi = values["w_rsi"]
            w_volume = values["w_volume"]
            x = ema(c, fast) - ema(c, slow)
            y = x - ema(x, signal)
            z = rsi(c, length)
            a = atr(length)
            out = (
                w_atr * (a - sma(a, length)) / dev(a, length)
                + w_macd * (y - sma(y, length)) / dev(y, length)
                + w_rsi * (z - sma(z, length)) / dev(z, length)
                + w_volume * (v - sma(v, volume_length)) / dev(v, volume_length)
            ) / (w_atr + w_macd + w_rsi + w_volume)
        elif name == "market_pressure_differential":
            length = values["length"]
            atr_length = values["atr_length"]
            scale = values["scale"]
            window = values["window"]
            body_weight = values["body_weight"]
            wick_weight = values["wick_weight"]
            a = maximum(h - low_price_value, 1e-06)
            b = h - maximum(o, c)
            d = minimum(o, c) - low_price_value
            x = ema(body_weight * (c - o) / a + wick_weight * (d - b) / a, length)
            y = x / maximum(dev(x, window), 1e-06)
            z = atr(atr_length) * scale * y
            out = (y, c + z, c - z)
        elif name == "relative_volatility_measure":
            length = values["length"]
            x = ((atr(3) + atr(5) + atr(8)) / 3 + (atr(55) + atr(89) + atr(144)) / 3) / 2
            y = bot(x, length)
            out = (x - y) / maximum(top(x, length) - y, 0.001) * 100
        elif name == "donchian_squeeze":
            length = values["length"]
            smoothing = values["smoothing"]
            lookback = values["lookback"]
            upper = values["upper"]
            lower = values["lower"]
            a = top(h, length)
            b = bot(low_price_value, length)
            x = sma((a - b) / ((a + b) / 2) * 100, smoothing)
            y = bot(x, lookback)
            z = nz(100 - (x - y) / (top(x, lookback) - y) * 100, 50)
            out = (z, up(z - upper), down(z - lower))
        elif name == "volatility_speedometer":
            length = values["length"]
            a = atr(14)
            b = lag(a, length)
            x = (a - b) / b * 100
            out = (x, sma(x, length))
        elif name == "exertion_meter":
            length = values["length"]
            window = values["window"]
            multiplier = values["multiplier"]
            x = (
                100
                * (
                    choose(h > lag(h), h - lag(h), 0)
                    + choose(
                        low_price_value < lag(low_price_value),
                        lag(low_price_value) - low_price_value,
                        0,
                    )
                )
                / lag(atr(length))
            )
            out = (x, sma(x, window) + multiplier * dev(x, window))
        elif name == "geometric_brownian_bands":
            length = values["length"]
            multiplier = values["multiplier"]
            x = log(c / lag(c))
            a = sma(c, length)
            b = multiplier * dev(x, length - 1) * sqrt(length)
            out = (a, a * exp(b), a * exp(-b))
        elif name == "volatility_of_returns":
            length = values["length"]
            annualize = values["annualize"]
            periods = values["periods"]
            mode = values["mode"]
            smoothing = values["smoothing"]
            x = dev(log(c / lag(c)), length) * annual(annualize, periods) * 100
            out = (x, average(x, smoothing, mode))
        elif name == "sortino_ratio":
            length = values["length"]
            risk_free = values["risk_free"]
            r = (c - lag(c)) / lag(c)
            out = (sma(r, length) - risk_free) / dev(choose(r > 0, 0, r), length)
        elif name == "system_quality_number":
            length = values["length"]
            r = c / lag(c) - 1
            out = sqrt(length) * sma(r, length) / dev(r, length)
        elif name == "short_long_volatility":
            smoothing = values["smoothing"]
            x = abs(c - lag(c))
            a = ema(x / peak(x), smoothing)
            b = ema(x / top(x, 100), smoothing)
            out = (a, 1 - b, 1 + 1 / (b / a))
        elif name == "volatility_arbitrage":
            delay = values["lag"]
            length = values["length"]
            multiplier = values["multiplier"]
            x = 100 * (c / lag(c, delay) - 1)
            y = dev(x, length) * multiplier
            out = (x, y, -y)
        elif name == "mean_open_close_percentage":
            length = values["length"]
            x = abs((c - o) / ((c + o) / 2) * 100)
            y = sma(x, length)
            out = ((c - o) / c * 100, y, -y)
        elif name == "value_chart":
            length = values["length"]
            a = 0.2 * sma(h - low_price_value, length)
            b = sma((h + low_price_value) / 2, length)
            out = ((o - b) / a, (h - b) / a, (low_price_value - b) / a, (c - b) / a)
        elif name == "radiant_mean_reversion":
            length = values["length"]
            multiplier = values["multiplier"]
            smoothing = values["smoothing"]
            a = hma(c, length)
            b = atr(length) * multiplier
            x = wma((c - (a - b)) / (a + b - (a - b)) * 100, smoothing)
            out = (x, up(x - 20), down(x - 80))
        elif name == "bar_overlap":
            length = values["length"]
            x = maximum(0, minimum(h, lag(h)) - maximum(low_price_value, lag(low_price_value))) / (
                h - low_price_value
            )
            out = (x, sma(x, length))
        elif name == "third_day_breakout":
            x = (h <= lag(h)) & (low_price_value >= lag(low_price_value))
            out = (x, prior(x) & (c >= lag(h, 2)), prior(x) & (c <= lag(low_price_value, 2)))
        elif name == "pivot_comparison":
            left = values["left"]
            right = values["right"]
            out = compare(h, low_price_value, left, right)
        elif name == "higher_order_pivots":
            width = values["width"]
            out = hierarchy(h, low_price_value, width)
        elif name == "icc_market_structure":
            left = values["left"]
            right = values["right"]
            a = carry(turn(h, left, right))
            b = -carry(turn(-low_price_value, left, right))
            x = c > a
            y = c < b
            out = (
                x,
                y,
                (h > a) & (c < a),
                (low_price_value < b) & (c > b),
                low_price_value > lag(h, 2),
                h < lag(low_price_value, 2),
                x & (lag(c) < lag(o)),
                y & (lag(c) > lag(o)),
            )
        elif name == "breakout_follow_through":
            length = values["length"]
            atr_length = values["atr_length"]
            buffer = values["buffer"]
            target = values["target"]
            failure = values["failure"]
            max_bars = values["max_bars"]
            a = atr(atr_length)
            x = up(c - (lag(top(h, length)) + buffer * a))
            y = down(c - (lag(bot(low_price_value, length)) - buffer * a))
            out = track(h, low_price_value, c, a, x, y, target, failure, max_bars)
        elif name == "consolidation_breakout":
            length = values["length"]
            min_bars = values["min_bars"]
            atr_length = values["atr_length"]
            multiplier = values["multiplier"]
            a = top(h, length)
            b = bot(low_price_value, length)
            x = a - b < atr(atr_length) * multiplier
            y = since(~x) >= min_bars
            z = prior(y) & ~y
            out = (a, b, y, z & (c > lag(a)), z & (c < lag(b)))
        elif name == "volatility_contraction_breakout":
            length = values["length"]
            volume_length = values["volume_length"]
            threshold = values["threshold"]
            a = top(maximum(c, o), length)
            b = bot(minimum(c, o), length)
            x = (a - b) / b * 100
            out = (x, (v > sma(v, volume_length)) & up(x - threshold))
        elif name == "mobo_bands":
            length = values["length"]
            displace = values["displace"]
            lower = values["lower"]
            upper = values["upper"]
            x = lag(sma(c, length), displace)
            y = lag(sma(c, length) + upper * dev(c, length), displace)
            z = lag(sma(c, length) + lower * dev(c, length), displace)
            s = nz(carry(choose(c > y, 2, choose(c < z, -2, missing))), 0)
            out = (x, y, z, s, (s != lag(s)) & (s == 2), (s != lag(s)) & (s == -2))
        elif name == "high_low_cycles":
            length = values["length"]
            a = bot(low_price_value, length)
            b = top(h, length)
            out = since(a < lag(a)) - since(b > lag(b))
        elif name == "high_low_difference":
            length = values["length"]
            a = abs(h - lag(h))
            b = abs(low_price_value - lag(low_price_value))
            out = (a, -b, a - b, ema(a - b, length))
        elif name == "trending_highs_lows":
            x = (c > lag(c)) & (low_price_value < lag(low_price_value))
            y = (c < lag(c)) & (h > lag(h))
            out = (
                (h > lag(h)) & (low_price_value > lag(low_price_value)) & ~y,
                (h < lag(h)) & (low_price_value < lag(low_price_value)) & ~x,
                x,
                y,
            )
        elif name == "impulse_base":
            threshold = values["threshold"]
            a = h - low_price_value
            b = abs(c - o)
            out = (
                choose(a > 0, b / a, 0),
                (a == 0) | (b < a * threshold),
                (a > 0) & (b > a * threshold),
            )
    columns = out if isinstance(out, tuple) else (out,)
    return pd.DataFrame(dict(zip(case["outputs"], columns, strict=True)), index=bars.index)


def market():
    """Variable volatility, volume bursts and known breakout paths on a regular clock."""
    n = 1300
    rng = np.random.default_rng(3003)
    c = 110 + 12 * np.sin(np.arange(n) * 0.084) + rng.normal(0, 3.2, n)
    o = c + rng.normal(0, 2, n)
    h = maximum(o, c) + rng.uniform(0.1, 2, n)
    low_price_value = minimum(o, c) - rng.uniform(0.1, 2, n)
    v = rng.uniform(50, 200, n)
    v[::73] *= 32
    # Hold a tight range then resolve upward, downward, or sideways.
    for start, direction, follow_through in ((230, 1, True), (420, -1, True), (690, 1, False)):
        for t in range(75):
            z = 110 + rng.uniform(-0.2, 0.2)
            if t >= 32:
                z += direction * (6 + (10 if follow_through and t > 32 else 0))
            i = start + t
            o[i], c[i], h[i], low_price_value[i] = z - 0.05, z, z + 1, z - 1
    return pd.DataFrame(
        dict(open=o, high=h, low=low_price_value, close=c, volume=v),
        index=pd.date_range("2020-01-01", periods=n, freq="D", tz="UTC"),
    )
