"""Independent numerical checks on complete positive OHLCV data."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools.expansion_004_reference import extreme, lag, up, window
from tools.expansion_006_reference import exp, hull, sign_state, strength, wma
from tools.expansion_006_reference import market as original_market

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_007.json").read_text()
)


def market():
    frame = original_market()
    rng = np.random.default_rng(744)
    frame.iloc[:, :4] *= (1 + rng.uniform(-0.002, 0.002, len(frame)))[:, None]
    frame.iloc[320:324, :4] = [
        [99, 101, 98, 100],
        [100, 130, 99, 129],
        [129, 134, 126, 133],
        [132, 133, 98, 101],
    ]
    frame.iloc[330:334, :4] = [
        [132, 134, 129, 130],
        [130, 131, 95, 96],
        [95, 99, 90, 93],
        [94, 132, 90, 130],
    ]
    frame.iloc[680:684, :4] = [
        [97, 99, 96, 98],
        [98, 138, 97, 137],
        [137, 143, 128, 141],
        [140, 142, 96, 99],
    ]
    for i, side in [(235, 1), (755, -1)]:
        frame.iloc[i - 25 : i, :4] = [[99, 101, 98, 100]] * 25
        frame.iloc[i - 18, :4] = [99, 101, 75, 100] if side == 1 else [99, 130, 98, 100]
        frame.iloc[i, :4] = [99, 180, 98.5, 100] if side == 1 else [99, 100.5, 20, 100]
    return frame


def carry(x, start=np.nan):
    result = []
    for v in x:
        if np.isfinite(v):
            start = v
        result.append(start)
    return np.array(result)


def piv(x, n):
    out = np.full(len(x), np.nan)
    for i in range(2 * n, len(x)):
        mid = x[i - n]
        if max(x[i - 2 * n : i - n]) <= mid and max(x[i - n + 1 : i + 1]) < mid:
            out[i] = mid
    return out


def adaptive(x, n):
    result = np.zeros(len(x))
    d = np.nan_to_num(np.diff(x, prepend=x[0]))
    for i in range(8, len(x)):
        s = d[i - 8 : i + 1]
        scale = sum(abs(s))
        g = abs(sum(s)) / scale * 2 / (n + 1) if scale else 0
        result[i] = result[i - 1] + g * (np.nan_to_num(x[i]) - result[i - 1])
    return result


@np.errstate(divide="ignore", invalid="ignore")
def reference(bars, name, alternate=False):
    case = CASES[name]
    params = {**case["defaults"], **(case["alternate"] if alternate else {})}
    o, h, low_price_value, c, v = [
        bars[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume")
    ]
    mid = (h + low_price_value) / 2
    tr = np.fmax(h, lag(c)) - np.fmin(low_price_value, lag(c))
    nan = np.full(len(c), np.nan)
    if name == "twin_range_filter":
        fast = params["fast"]
        slow = params["slow"]
        fast_factor = params["fast_factor"]
        slow_factor = params["slow_factor"]
        d = abs(c - lag(c))
        band = (
            sum(
                exp(exp(d, n), 2 * n - 1) * f for n, f in [(fast, fast_factor), (slow, slow_factor)]
            )
            / 2
        )
        x = nan.copy()
        for j in range(1, len(c)):
            x[j] = np.clip(0 if j == 1 else x[j - 1], c[j] - band[j], c[j] + band[j])
        m = sign_state(x > lag(x), x < lag(x))
        side = sign_state((c > x) & (m > 0) & (c != lag(c)), (c < x) & (m < 0) & (c != lag(c)))
        out = x, (side == 1) & (lag(side) == -1), (side == -1) & (lag(side) == 1)
    elif name == "volume_adjusted_schaff_trend_cycle":
        length = params["length"]
        fast = params["fast"]
        slow = params["slow"]
        factor = params["factor"]
        volume_length = params["volume_length"]

        def pct(x):
            low = extreme(x, length, False)
            return carry(100 * (x - low) / (extreme(x, length) - low), 0.0)

        a = (exp(c, fast) - exp(c, slow)) * v / window(v, volume_length)
        b = pct(exp(pct(a), length))
        for j in range(1, len(c)):
            b[j] = b[j - 1] + factor * (b[j] - b[j - 1])
        out = (b,)
    elif name == "triple_smoothed_signals":
        length = params["length"]
        signal = params["signal"]
        x = c
        for _ in range(3):
            x = exp(x, length)
        y = exp(x, signal)
        out = x, y, up(x - y), up(y - x)
    elif name == "jon_andersen_standard_error_bands":
        length = params["length"]
        smooth = params["smooth"]
        blocks = np.lib.stride_tricks.sliding_window_view(mid, length)[2:]
        design = np.column_stack([np.ones(length), np.arange(length)])
        coef = np.linalg.lstsq(design, blocks.T, rcond=None)[0]
        fit = design @ coef
        line = window(np.r_[nan[: length + 1], fit[-1]], smooth)
        width = 2 * window(
            np.r_[nan[: length + 1], np.linalg.norm(blocks.T - fit, axis=0) / np.sqrt(length - 2)],
            smooth,
        )
        d = line - lag(line)
        out = line, line + width, line - width, (d > 0) & (lag(d) < 0), (d < 0) & (lag(d) > 0)
    elif name == "ehlers_price_radio":
        length = params["length"]
        delay = params["delay"]
        x = c - np.roll(c, delay)
        x[:delay] = np.nan
        a = window(extreme(abs(x), 4), length)
        out = (
            x,
            a,
            -a,
            window(
                np.minimum(extreme(x, length), np.maximum(extreme(x, length, False), 10 * x)),
                length,
            ),
        )
    elif name == "smart_money_interest_index":
        length = params["length"]
        flow = params["flow"]
        span = params["span"]
        threshold = params["threshold"]

        def index(mask):
            a = np.where(mask, c / lag(c), 1).cumprod()
            return strength(a - exp(a, 255), flow)

        a = window(index(v < lag(v)) / index(v > lag(v)), length, np.sum)
        x = a / extreme(a, span)
        out = x, up(x - threshold), up(threshold - x)
    elif name == "trend_magic_enhanced":
        length = params["length"]
        period = params["period"]
        factor = params["factor"]
        scale = window(tr, period) * factor
        line = nan.copy()
        for j in range(period - 1, len(c)):
            prev = 0 if j == period - 1 else line[j - 1]
            segment = c[j - length + 1 : j + 1]
            line[j] = (
                max(prev, low_price_value[j] - scale[j])
                if j >= length - 1 and np.ptp(segment) > 0 and c[j] >= segment.mean()
                else min(prev, h[j] + scale[j])
            )
        out = line, sign_state(up(low_price_value - line), up(line - h))
    elif name == "super_smoother_ma_oscillator":
        length = params["length"]
        fast = params["fast"]
        slow = params["slow"]
        signal = params["signal"]
        threshold = params["threshold"]
        k = 1.414 * 3.14159 / length
        q = np.exp(-k)
        coeff = np.array([2 * q * np.cos(k), -q * q])
        a = np.zeros(len(c) + 2)
        for j, value in enumerate(c + np.r_[0, c[:-1]]):
            a[j + 2] = (1 - coeff.sum()) * value / 2 + coeff @ a[j : j + 2][::-1]
        x = exp(a[2:], fast) - exp(a[2:], slow)
        y = exp(x, signal)
        lim = exp(tr, 20, True) * threshold
        out = x, y, x - y, up(x - y) & (x - y > lim), up(y - x) & (y - x > lim)
    elif name == "adx_divergence_gap_monitor":
        length = params["length"]
        smooth = params["smooth"]
        threshold = params["threshold"]
        a = h - lag(h)
        b = lag(low_price_value) - low_price_value
        span = exp(np.r_[np.nan, tr[1:]], length, True)

        def di(x, y):
            return 100 * exp(np.where(x > np.maximum(0, y), x, 0), length, True) / span

        p, m = di(a, b), di(b, a)
        x = exp(abs(p - m) / (p + m) * 100, length, True)
        active = x > exp(x, smooth) + 5
        jump = np.fmax(p - lag(p), m - lag(m))
        out = (
            x,
            p,
            m,
            (jump > threshold) | ((lag(x) < 14) & (jump > 15)),
            active & (x >= p + 20) & (p < 14) & (m > lag(m)),
            active & (x >= m + 25) & (m < 14) & (p > lag(p)),
        )
    elif name == "adaptive_connors_rsi":
        length = params["length"]
        streak = params["streak"]
        period = params["period"]
        span = params["span"]
        threshold = params["threshold"]
        run = np.full(len(c), -1.0)
        for j in range(1, len(c)):
            direction = np.sign(c[j] - c[j - 1])
            run[j] = direction * (1 + (abs(run[j - 1]) if direction == np.sign(run[j - 1]) else 0))
        roc = (c - lag(c)) / lag(c)
        rk = nan.copy()
        for j in range(period, len(c)):
            rk[j] = 100 * np.count_nonzero(roc[j - period : j] <= roc[j]) / period
        x = (strength(c, length) + strength(run, streak) + rk) / 3
        z = (x - window(x, span)) / window(x, span, np.std)
        mode = abs(z) > threshold
        out = x, z, mode, sign_state(x > 70 - 5 * mode, x < 30 + 5 * mode)
    elif name == "price_heat_meter":
        length = params["length"]
        a = extreme(h, length)
        b = extreme(low_price_value, length, False)
        x = 100 * (c - b) / (a - b)
        out = (
            x,
            carry(np.where((lag(h) == lag(a)) & (h < a), x, np.nan)),
            carry(np.where((lag(low_price_value) == lag(b)) & (low_price_value > b), x, np.nan)),
        )
    elif name == "stochastic_candles":
        step = params["step"]
        windows = params["windows"]
        smooth = params["smooth"]
        scores = []
        for n in range(step, windows * step + 1, step):
            low = window(low_price_value, n, np.min)
            scores.append(exp((c - low) * 100 / (window(h, n, np.max) - low), smooth))
        out = (np.mean(scores, axis=0),)
    elif name == "bias_and_sentiment_strength":
        volume_length = params["volume_length"]
        m = exp(c, 12) - exp(c, 26)
        r = strength(c, 14)
        lo = window(low_price_value, 21, np.min)
        k = window((c - lo) / (window(h, 21, np.max) - lo), 14)
        tp = (h + low_price_value + c) / 3
        out = (
            2 * (m - exp(m, 9)),
            np.where((r == 100) | (r == 0), r, r - 50) / 5,
            15 * (k - window(k, 14)),
            0.6 * (window(mid, 5) - window(mid, 34)),
            exp(mid, 5, True) - exp(mid, 13, True),
            window(tp * v, volume_length, np.sum) / window(v, volume_length, np.sum)
            - window(tp, volume_length),
        )
    elif name == "momentum_trail_oscillator":
        length = params["length"]
        width = params["width"]
        price = hull(c, length // 3)
        d = price - lag(price)
        x = 100 * exp(exp(d, length), length) / exp(exp(abs(d), length), length)
        midpoint = wma(x, 2)
        r = hull(abs(x - lag(x)), 5) * width
        a, b = nan.copy(), nan.copy()
        direction = np.ones(len(c))
        for sign, line in ((1, a), (-1, b)):
            raw = np.zeros(len(c))
            for j in range(len(x)):
                prev = 0 if j == 0 or np.isnan(line[j - 1]) else line[j - 1]
                level = midpoint[j] + sign * r[j]
                raw[j] = (
                    level
                    if np.isfinite(level)
                    and (sign * level < sign * prev or (j and sign * x[j - 1] > sign * prev))
                    else prev
                )
                if j >= 14:
                    line[j] = np.average(raw[j - 14 : j + 1], weights=np.arange(1, 16))
        for j in range(1, len(c)):
            direction[j] = (
                (-1 if x[j] < b[j] else 1) if direction[j - 1] > 0 else (1 if x[j] > a[j] else -1)
            )
        out = x, a, b, direction, up(40 - x), up(x + 40)
    elif name == "liquidity_pools":
        depth = params["depth"]
        a = carry(piv(h, depth))
        b = -carry(piv(-low_price_value, depth))
        out = a, b, up(h - a), up(b - low_price_value)
    elif name == "fair_value_gap_detector":
        length = params["length"]
        width = params["width"]

        def gaps(top, bottom, delta):
            body = lag(delta)
            spread = lag(top - bottom)
            new = (
                (bottom > lag(top, 2))
                & (top > lag(top))
                & (spread >= width * exp(tr, length, True))
                & (((body > 0) & (lag(body) > 0)) | (abs(body) > 0.7 * spread))
            )
            touch = np.zeros(len(c), bool)
            live = np.nan
            for j in range(len(c)):
                if new[j]:
                    live = bottom[j]
                elif bottom[j] <= live:
                    touch[j] = True
                    live = np.nan
            return new, carry(np.where(new, bottom, np.nan)), touch

        a, b, u = gaps(h, low_price_value, c - o)
        d, e, f = gaps(-low_price_value, -h, o - c)
        out = a, d, b, -e, u, f
    elif name == "equal_high_low":
        length = params["length"]
        threshold = params["threshold"]
        tolerance = params["tolerance"]
        a, b = abs(h - lag(h)), abs(low_price_value - lag(low_price_value))
        tol = exp(a + b, length) * tolerance / 2
        r = strength(c, 14)
        out = (
            tol,
            (a < tol) & ~np.r_[False, (a < tol)[:-1]] & (r > 50 + threshold),
            (b < tol) & ~np.r_[False, (b < tol)[:-1]] & (r < 50 - threshold),
        )
    elif name == "balanced_price_range":
        limit = params["limit"]
        threshold = params["threshold"]
        last = {}
        a, b = nan.copy(), nan.copy()
        side = np.zeros(len(c))
        for j in range(2, len(c) - 1):
            if low_price_value[j] > h[j - 2]:
                s, x, y = 1, h[j - 2], low_price_value[j]
            elif h[j] < low_price_value[j - 2]:
                s, x, y = -1, h[j], low_price_value[j - 2]
            else:
                continue
            last[s] = j, x, y
            if -s in last:
                k, lo, hi = last[-s]
                if j - k <= limit and min(y, hi) - max(x, lo) >= threshold:
                    side[j + 1] = s
                    a[j + 1] = max(x, lo)
                    b[j + 1] = min(y, hi)
        out = side == 1, side == -1, a, b
    elif name == "rsi_swing_indicator":
        length = params["length"]
        upper = params["upper"]
        lower = params["lower"]
        r = strength(c, length)
        s = sign_state(r >= upper, r <= lower)
        a, b = nan.copy(), nan.copy()
        start = 0
        for j in np.flatnonzero(np.diff(s)) + 1:
            if s[j - 1] > 0:
                a[j] = max(h[start:j])
            if s[j - 1] < 0:
                b[j] = min(low_price_value[start:j])
            start = j
        out = r, s, a, b
    elif name == "rsi_range_breakouts":
        length = params["length"]
        span = params["span"]
        width = params["width"]
        x = strength(c, length)
        a = np.where(c > window(c, span), 55.0, 45.0)
        inside = (x >= a - width) & (x <= a + width)
        out = a, inside, x > a + width, x < a - width, np.r_[False, inside[:-1]] & ~inside
    elif name == "volume_pressure_analysis":
        length = params["length"]
        a = abs(c - o)
        x = a / lag(window(a, length))
        y = v / lag(window(v, length))
        out = x, y, x - y
    elif name == "rolling_atr_bands":
        length = params["length"]
        width = params["width"]
        scale = exp(tr, length, True) * width
        a, b = [exp(c + s * scale, 3, True) for s in [1, -1]]
        out = a, b, c > a, c < b, (c <= a) & (h > a), (c >= b) & (low_price_value < b)
    elif name == "pivot_price_change_rate":
        depth = params["depth"]

        def move(a, b):
            hi, lo = piv(a, depth), piv(-b, depth)
            result = nan.copy()
            pos = None
            opposite = -1
            for j in range(len(c)):
                if np.isfinite(lo[j]):
                    opposite = j
                if np.isfinite(hi[j]) and (
                    (opposite >= 0 and (pos is None or opposite > pos + depth))
                    or (pos is not None and hi[j] > a[pos])
                ):
                    pos = j - depth
                if pos is not None:
                    result[j] = 100 * (a[pos] - np.min(b[pos + 1 : j + 1])) / abs(a[pos])
            return result

        out = move(-low_price_value, -h), move(h, low_price_value)
    elif name == "delta_rsi_oscillator":
        length = params["length"]
        window_size = params["window_size"]
        signal = params["signal"]
        x = strength(c, length)
        r, e = nan.copy(), nan.copy()
        t = np.arange(window_size)
        for i in range(length + window_size - 1, len(c)):
            segment = x[i + 1 - window_size : i + 1]
            poly = np.polyfit(t, segment, 2)
            r[i] = 2 * poly[0] * t[-1] + poly[1]
            e[i] = (
                np.linalg.norm(segment - np.polyval(poly, t))
                / np.sqrt(window_size)
                / segment.mean()
            )
        out = r, e, exp(r, signal), up(r), up(-r)
    elif name == "obv_divergence":
        depth = params["depth"]
        span = params["span"]
        limit = params["limit"]
        x = np.cumsum(np.sign(np.diff(c, prepend=c[0])) * v)
        avg = exp(c, span)

        def compare(px, sign):
            result = np.zeros(len(px), bool)
            prev = None
            for j in np.flatnonzero(np.isfinite(piv(px, depth))):
                k = j - depth
                if sign * (c[k] - avg[j]) <= 0:
                    continue
                if prev is not None:
                    result[j] = (
                        depth < limit
                        and k - prev < limit
                        and px[k] > px[prev]
                        and sign * x[k] < sign * x[prev]
                    )
                prev = k
            return result

        out = x, compare(-low_price_value, -1), compare(h, 1)
    elif name == "adx_volatility_waves":
        length = params["length"]
        smooth = params["smooth"]
        period = params["period"]
        width = params["width"]
        factor = params["factor"]
        a, b = h - lag(h), lag(low_price_value) - low_price_value

        def dm(d, e):
            return exp(np.r_[np.nan, np.maximum(d[1:], 0) * (d[1:] > e[1:])], period, True)

        x, y = dm(a, b), dm(b, a)
        z = exp(np.where(x + y == 0, 0, 100 * abs(x - y) / (x + y)), period, True)
        dev = window(c, length, np.std) * (width + width * factor * z / 100)
        base = window(window(c, length) + 0 * z, smooth)
        off = window(dev, smooth)
        out = z, base + off, base - off, 2 * off
    elif name == "progressive_trend_tracker":
        length = params["length"]
        fast = params["fast"]
        slow = params["slow"]
        span = params["span"]
        x = extreme(extreme(h, fast, False), slow)
        y = extreme(extreme(low_price_value, fast), slow, False)
        out = (
            extreme(adaptive(x, length) - 2 * window(x, length, np.std), span),
            extreme(adaptive(y, length) + 2 * window(y, length, np.std), span, False),
        )
    elif name == "bollinger_ott_spread":
        length = params["length"]
        period = params["period"]
        percent = params["percent"]
        base = adaptive(c, length)

        def ott(x):
            z = adaptive(x, period)
            lo = z - z * percent * 0.01
            hi = z + z * percent * 0.01
            s = 1
            result = nan.copy()
            for j, value in enumerate(z):
                if j:
                    if value > lo[j - 1]:
                        lo[j] = max(lo[j], lo[j - 1])
                    if value < hi[j - 1]:
                        hi[j] = min(hi[j], hi[j - 1])
                    if s == 1 and value < lo[j - 1]:
                        s = -1
                    elif s == -1 and value > hi[j - 1]:
                        s = 1
                stop = lo[j] if s == 1 else hi[j]
                result[j] = stop * (200 + (percent if value > stop else -percent)) / 200
            return lag(result, 2)

        a, b = [ott(base + sign * 2 * window(c, length, np.std)) for sign in [1, -1]]
        out = base, a, b, a - b
    elif name == "adaptive_money_flow_index":
        length = params["length"]
        span = params["span"]
        iterations = params["iterations"]
        tp = (h + low_price_value + c) / 3
        x = tp * v
        a = window(np.where(tp > lag(tp), x, 0.0), length, np.sum)
        b = window(np.where(tp < lag(tp), x, 0.0), length, np.sum)
        raw = 100 * a / (a + b)
        raw[:length] = np.nan
        history = []
        centers = np.array([20.0, 50.0, 80.0])
        for j, obs in enumerate(raw):
            if obs > 0:
                y = raw[max(0, j - span) : j + 1]
                centers = np.array([20.0, 50.0, 80.0])
                for _ in range(iterations):
                    dist = abs(y[:, None] - centers)
                    winner = dist == dist.min(axis=1, keepdims=True)
                    winner[winner.sum(axis=1) != 1] = False
                    centers = np.array(
                        [np.average(y[mask]) if mask.any() else np.nan for mask in winner.T]
                    )
            history.append(centers)
        lo, md, hi = np.array(history).T
        out = raw, lo, md, hi, 100 * (raw - lo) / (hi - lo)
    elif name == "redk_auto_stepping_ladder":
        length = params["length"]
        period = params["period"]
        width = params["width"]
        x = (h + low_price_value + c) / 3

        def quantize(price, mid):
            if price <= 0.01:
                return mid
            for limit, step in zip(
                [2, 5, 10, 30, 100, 300, 500, 1000, 2000, 5000, 10000, 20000, 50000, np.inf],
                [0.01, 0.02, 0.1, 0.2, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000],
            ):
                if price < limit:
                    return np.floor(mid / step + 0.5) * step

        line = np.array(
            [
                quantize(val, m)
                for val, m in zip(
                    x, (extreme(h, length) + extreme(low_price_value, length, False)) / 2
                )
            ]
        )
        w = (1 + 2 * (np.power(500.0, 1 / 4) - 1)) ** np.arange(5, 0, -1)
        wave = wma(np.r_[nan[:4], np.convolve(x, w / w.sum(), "valid")], 3)
        band = carry(np.where(abs(line - lag(line)) > 0, width * exp(tr, period, True), np.nan))
        out = line, wave, line + band, line - band, up(wave - line), up(line - wave)
    elif name == "williams_fractal_trailing_stops":
        depth = params["depth"]
        buffer = params["buffer"]

        def levels(prices):
            found = lag(prices, depth) == window(prices, depth * 2 + 1, np.max)
            for j in range(1, len(found)):
                if found[j - 1]:
                    found[j] = False
            return carry(np.where(found, lag(prices, depth), np.nan)), carry(
                np.where(found, np.arange(len(c)) - depth, np.nan), 0
            )

        hi, ix = levels(h)
        lo, iy = levels(-low_price_value)
        a, b = nan.copy(), nan.copy()
        s = np.zeros(len(c))
        u, d = np.zeros(len(c), bool), np.zeros(len(c), bool)
        for j in range(len(c)):
            a[j] = max(-lo[j] * (1 - buffer / 100), a[j - 1])
            b[j] = min(hi[j] * (1 + buffer / 100), b[j - 1])
            d[j] = s[j - 1] >= 0 and c[j] < a[j]
            u[j] = s[j - 1] <= 0 and c[j] > b[j] and not d[j]
            s[j] = 1 if u[j] else -1 if d[j] else s[j - 1]
            if u[j] and s[j - 1] < 0:
                a[j] = min(low_price_value[int(iy[j]) : j + 1]) * (1 - buffer / 100)
            if d[j] and s[j - 1] > 0:
                b[j] = max(h[int(ix[j]) : j + 1]) * (1 + buffer / 100)
        out = np.where(s >= 0, a, np.nan), np.where(s <= 0, b, np.nan), u, d
    elif name == "divergence_weighted_supertrend":
        length = params["length"]
        depth = params["depth"]
        factor = params["factor"]
        sensitivity = params["sensitivity"]
        avg = window(abs(c - o), 6)
        z = exp(window(np.where(avg == 0, 0, (c - o) / avg), 6, np.sum) * 100 / 12, 7)

        def divergences(signal, prices):
            points = np.flatnonzero(np.isfinite(piv(signal, depth))) - depth
            flags = np.zeros(len(c), bool)
            for i, j in zip(points, points[1:]):
                flags[j + depth] = signal[j] < signal[i] and prices[j] > prices[i]
            return flags

        u, d = divergences(-z, -low_price_value), divergences(z, h)
        a, b = nan.copy(), nan.copy()
        state = np.zeros(len(c))
        scale = np.full(len(c), float(factor))
        last = -300
        kind = 0
        for j, r in enumerate(exp(tr, length, True)):
            prev = state[j - 1]
            upper = b[j - 1] if np.isfinite(b[j - 1]) else mid[j]
            lower = a[j - 1] if np.isfinite(a[j - 1]) else mid[j]
            state[j] = (
                1 if prev <= 0 and c[j] > upper else -1 if prev >= 0 and c[j] < lower else prev
            )
            if u[j] or d[j]:
                last = j
                kind = 1 if u[j] else -1
            elif prev != state[j]:
                last = -300
            if j - last <= 200 and kind == -state[j] and prev == state[j]:
                scale[j] *= 1 - sensitivity
            a[j], b[j] = mid[j] - scale[j] * r, mid[j] + scale[j] * r
            if state[j] == 1:
                a[j] = max(a[j], a[j - 1])
            if state[j] == -1:
                b[j] = min(b[j], b[j - 1])
        out = np.where(state == 1, a, b), state, u, d, scale
    elif name == "tweezers_and_kangaroo_tail":
        length = params["length"]
        limit = params["limit"]
        span = params["span"]
        upper = h - np.maximum(c, o)
        lower = np.minimum(c, o) - low_price_value

        def match(price, wick):
            found = np.zeros(len(c), bool)
            for i, x in enumerate(price):
                if not wick[i] > 0:
                    continue
                for j in range(i - 1, max(-1, i - limit - 1), -1):
                    if wick[j] <= 0:
                        break
                    a, b = sorted([wick[i], wick[j]])
                    if (
                        b / a <= 1.5
                        and abs(x - price[j]) < 0.2 * b
                        and price[j] == max(price[max(0, j - length + 1) : j + 1])
                    ):
                        found[i] = True
                        break
                    if price[j] >= x:
                        break
            return found

        top = h == extreme(h, span)
        bot = low_price_value == extreme(low_price_value, span, False)
        amp = 5 * exp(tr, 50, True)
        avg = window(upper, 50)
        side = 0
        last = prior = 0
        value = previous = 0.0
        bear = np.zeros(len(c), bool)
        bull = bear.copy()
        for i in range(1, len(c)):
            change = 1 if top[i] and not bot[i] else -1 if bot[i] and not top[i] else side
            px = h[i] if change == 1 else low_price_value[i]
            if change != side:
                previous, prior = value, last
                value, last = px, i
                side = change
            elif (px - value) * side > 0:
                value, last = px, i
            a, b = sorted((o[i], c[i]))
            if (
                value == px
                and low_price_value[i - 1] < a < b < h[i - 1]
                and last - prior > 8
                and (value - previous) * side > amp[i]
            ):
                minimum = max(3 * (b - a), 2 * avg[i])
                bear[i] = (
                    side == 1
                    and top[i]
                    and upper[i] >= minimum
                    and b <= (2 * low_price_value[i] + h[i]) / 3
                )
                bull[i] = (
                    side == -1
                    and bot[i]
                    and lower[i] >= minimum
                    and a >= (2 * h[i] + low_price_value[i]) / 3
                )
        out = match(h, upper), match(-low_price_value, lower), bear, bull
    else:
        raise KeyError(name)
    return pd.DataFrame(dict(zip(case["outputs"], out, strict=True)), index=bars.index)
