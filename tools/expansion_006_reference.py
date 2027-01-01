"""Independent array and scalar oracles for positive, complete OHLCV bars."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from tools.expansion_004_reference import lag, window, extreme, up, market as base_market

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_006.json").read_text()
)


def market():
    """Add a rapid repricing and a failed breakout for sparse signal tests."""
    bars = base_market()
    bars.iloc[375:475, :4] *= 8
    # A new extreme after the shock can occur below the long trend filter.
    bars.iloc[490, :4] = [151, 152, 146, 151.9]
    bars.iloc[490, 4] = 100000
    bars.iloc[491, :4] = [154, 155, 148, 150]
    bars.iloc[491, 4] = 200000
    return bars


def exp(x, n, wilder=False):
    y = np.full(len(x), np.nan)
    valid = np.flatnonzero(np.isfinite(x))
    start = n if wilder else 1
    if len(valid) >= start:
        y[valid[start - 1]] = np.mean(x[valid[:start]])
        alpha = 1 / n if wilder else 2 / (n + 1)
        for k in range(start, len(valid)):
            y[valid[k]] = alpha * x[valid[k]] + (1 - alpha) * y[valid[k - 1]]
    return y


def wma(x, n):
    weights = np.arange(1, n + 1)
    return window(x, n, lambda block, axis: block @ weights / weights.sum())


def hull(x, n):
    return wma(2 * wma(x, max(1, n // 2)) - wma(x, n), int(np.sqrt(n)))


def strength(x, n):
    change = x - lag(x)
    gain = exp(np.maximum(change, 0), n, True)
    loss = exp(np.maximum(-change, 0), n, True)
    return np.where(loss <= 1e-10, 100, np.where(gain <= 1e-10, 0, 100 - 100 / (1 + gain / loss)))


def sign_state(positive, negative):
    state = 0
    values = []
    for a, b in zip(positive, negative):
        if a:
            state = 1
        elif b:
            state = -1
        values.append(state)
    return np.array(values)


def low(x, n):
    return extreme(x, n, False)


def deviation(x, n):
    return window(x, n, np.std)


def hilbert(x, lp, hp):
    a = 1 - np.tan(np.pi / 4 - 0.707 * np.pi / hp)

    def pair(n, k):
        radius = np.exp(-1.414 * k / n)
        return 2 * radius * np.cos(1.414 * np.pi / n), -(radius**2)

    b, d = pair(lp, 3.14155926)
    f, g = pair(10, 3.1415926)
    high = np.zeros(len(x))
    filtered = high.copy()
    real = np.full(len(x), np.nan)
    imag = high.copy()
    peak = qpeak = prev = 0.0
    for i in range(2, len(x)):
        high[i] = (
            (1 - a / 2) ** 2 * (x[i] + x[i - 2] - 2 * x[i - 1])
            + 2 * (1 - a) * high[i - 1]
            - (1 - a) ** 2 * high[i - 2]
        )
        filtered[i] = (
            (1 - b - d) * np.mean(high[i - 1 : i + 1]) + b * filtered[i - 1] + d * filtered[i - 2]
        )
        peak = max(0.991 * peak, abs(filtered[i]))
        real[i] = filtered[i] / peak
        delta = real[i] - np.nan_to_num(real[i - 1])
        qpeak = max(0.991 * qpeak, abs(delta))
        norm = delta / qpeak
        imag[i] = (1 - f - g) * (norm + prev) / 2 + f * imag[i - 1] + g * imag[i - 2]
        prev = norm
    imag[:2] = np.nan
    return real, imag


@np.errstate(divide="ignore", invalid="ignore")
def reference(bars, name, alternate=False):
    case = CASES[name]
    values = {**case["defaults"], **(case["alternate"] if alternate else {})}
    p = values.get
    o, h, low_price_value, c, v = [
        bars[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")
    ]
    n = p("length")
    m = p("smooth")
    w = p("window")
    tr = np.maximum(h, np.nan_to_num(lag(c), nan=-np.inf)) - np.minimum(
        low_price_value, np.nan_to_num(lag(c), nan=np.inf)
    )

    def atr(period):
        return exp(tr, period, True)

    def macd(x):
        return exp(x, p("fast")) - exp(x, p("slow"))

    def swing(x):
        rising = x > lag(x)
        before = np.r_[False, rising[:-1]]
        return x, rising & ~before, before & ~rising

    if name == "macd_as":
        line = macd(c)
        y = line - exp(line, p("signal"))
        out = y, exp(y, p("signal"))
    elif name == "webbys_rsi":
        y = 100 * (low_price_value - exp(c, n)) / c
        out = (
            y,
            np.where(y > 0, y, np.nan),
            np.maximum(0, np.nan_to_num((exp if p("exponential") else window)(y, m))),
        )
    elif name == "redk_relative_dual_roc":
        x = h + low_price_value + c
        out = tuple(wma((x / lag(x, k) - 1) * 100 / k, m) for k in (p("fast"), p("slow")))
    elif name == "median_macd":
        line = macd(window(c, n, lambda a, axis: np.sort(a, axis=axis)[:, (n - 1) // 2]))
        trigger = exp(line, p("signal"))
        out = line, trigger, line - trigger
    elif name == "rsi_bands":
        mid = exp((h + low_price_value + c + o) / 4, n)
        spread = atr(n)
        out = mid - 3 * spread, mid - spread, mid, mid + spread, mid + 3 * spread
    elif name == "volatility_adjusted_ewma":
        result = np.full(len(c), np.nan)
        for i, width in enumerate(atr(p("atr_length"))):
            last = result[i - 1]
            result[i] = (
                c[i]
                if np.isnan(last)
                else last + 2 * (c[i] - last) / (1 + n + n * p("factor") * width / c[i])
            )
        y = window(result, m)
        out = y, sign_state(y > lag(y), y < lag(y))
    elif name == "normalized_jurik_moving_average":
        x = exp(c, n)
        score = (x - window(x, w)) / deviation(x, w)
        out = score, up(score), up(-score)
    elif name == "cvd_divergence_volume_profile":
        delta = np.cumsum((c - o) * v)
        a = p("profile")
        d = p("divergence")
        top = extreme(h, a)
        bottom = low(low_price_value, a)
        point = np.array(
            [c[i] if v[i] >= max(v[max(0, i - a + 1) : i + 1]) else np.nan for i in range(len(c))]
        )
        for i in range(1, len(c)):
            if np.isnan(point[i]):
                point[i] = point[i - 1]
        near = np.minimum.reduce([abs(c - x) for x in (point, top, bottom)]) < c * p("threshold")
        avg = window(c, p("trend_length"))
        long = (
            near
            & (low_price_value < np.nan_to_num(lag(low(low_price_value, d))))
            & (delta > np.nan_to_num(lag(low(delta, d))))
        )
        short = (
            near
            & (h > np.nan_to_num(lag(extreme(h, d))))
            & (delta < np.nan_to_num(lag(extreme(delta, d))))
        )
        if p("trend_filter"):
            long &= c > avg
            short &= c < avg
        else:
            avg[:] = np.nan
        out = delta, top, bottom, point, avg, long, short
    elif name == "adaptive_price_zone_oscillator":
        price = h + low_price_value + c
        distance = price - lag(exp(price, m))
        band = lag(exp(abs(price - lag(price)), n)) * p("threshold")
        state = sign_state(distance > band, distance < -band)
        out = state, up(state), up(-state)
    elif name in ("rsi_normalized_fisher", "rsi_chop_filter", "stocashi"):
        x = strength(c, n)
        if name == "rsi_chop_filter":
            out = (
                x,
                (x > 40) & (x < 60),
                (x > 45) & (x < 55),
                x < 30,
                x > 70,
                up(x - 30),
                up(70 - x),
            )
        elif name == "stocashi":
            k = window(100 * (x - low(x, w)) / (extreme(x, w) - low(x, w)), m) - 50
            end = (k + window(k, p("signal"))) / 2
            start = lag(end)
            out = start, np.maximum.reduce([start, k, end]), np.minimum.reduce([start, k, end]), end
        else:
            y = window(x, m)
            a = p("oversold")
            b = p("overbought")
            period = p("fisher_length")
            bottom = low(low_price_value, period)
            raw = ((h + low_price_value) / 2 - bottom) / (extreme(h, period) - bottom)
            z = np.empty(len(c))
            last = 50.0
            for i, val in enumerate(raw):
                z[i] = 33 * val + 0.67 * last
                last = z[i] if np.isfinite(z[i]) else 50.0
            buy = up(x - y) & (z < a)
            sell = up(y - x) & (z > b)
            out = (
                x,
                y,
                z,
                buy & (x < a) & (y < a),
                buy & (x > a) & (x < 50),
                sell & (x > b) & (y > b),
                sell & (x < b) & (x > 50),
            )
    elif name == "goertzel":
        angle = 2 * np.pi / p("period")
        current = np.zeros(len(c))
        old = current.copy()
        for i in range(1, n + 1):
            current, old = lag(c, i) + 2 * np.cos(angle) * current - old, current
        real = current * np.cos(angle) - old
        quad = current * np.sin(angle)
        out = real, quad, real * real + quad * quad, 2 * np.pi * np.arctan(real / quad)
    elif name == "hilbert_transformer":
        out = hilbert(c, p("lowpass"), p("highpass"))
    elif name == "autocorrelation":
        delay = p("lag")
        result = np.full(len(c), np.nan)
        for end in range(n + delay, len(c) + 1):
            result[end - 1] = np.corrcoef(c[end - n : end], c[end - delay - n : end - delay])[0, 1]
        out = (result,)
    elif name == "fractal_dimension_index":
        path = np.lib.stride_tricks.sliding_window_view(c, n)
        unit = (path - path.min(axis=1)[:, None]) / np.ptp(path, axis=1)[:, None]
        length = np.sqrt(np.diff(unit, axis=1) ** 2 + n**-2).sum(axis=1)
        out = (np.r_[np.full(n - 1, np.nan), 1 + np.log(2 * length) / np.log(2 * n)],)
    elif name == "r_squared_trend_strength":
        fit = window(
            h + low_price_value,
            n,
            lambda a, axis: np.array([np.corrcoef(np.arange(n), row)[0, 1] ** 2 for row in a]),
        )
        active = sign_state(up(fit - p("lower")), up(p("upper") - fit)) > 0
        z = c
        layers = []
        for _ in range(6):
            z = exp(z, m)
            layers.append(z)
        q = p("factor")
        t = (
            (1 + q) ** 3 * layers[2]
            - 3 * q * (1 + q) ** 2 * layers[3]
            + 3 * q * q * (1 + q) * layers[4]
            - q**3 * layers[5]
        )
        state = sign_state(active & (t > lag(t)), active & (t < lag(t)))
        out = (
            fit,
            active,
            state,
            (state == 1) & (lag(state) == -1),
            (state == -1) & (lag(state) == 1),
        )
    elif name in ("parkinson_volatility", "garman_klass_yang_zhang"):
        logrange = np.log(h) - np.log(low_price_value)
        if name == "parkinson_volatility":
            var = window(logrange**2, n) / np.log(16)
        elif p("pine_variant"):
            var = np.full(len(c), np.nan)
            for i in range(n - 1, len(c)):
                block = slice(i + 1 - n, i + 1)
                other = np.r_[c[i + 2 - n : i + 1], c[i]]
                var[i] = np.mean(
                    0.5 * logrange[block] ** 2
                    + (o[block] - other) ** 2
                    + (1 - np.log(4)) * (c[block] - other) ** 2
                )
        else:
            var = window(
                (np.log(o) - lag(np.log(c))) ** 2
                + 0.5 * logrange**2
                + (1 - np.log(4)) * (np.log(c) - np.log(o)) ** 2,
                n,
            )
        raw = np.sqrt(var)
        out = ((raw - low(raw, n)) / (extreme(raw, n) - low(raw, n)) if p("normalize") else raw,)
    elif name == "volatility_cone":
        log = np.log(c)
        size = deviation(log - lag(log), n) * np.sqrt(p("horizon")) * p("z")
        out = exp(np.exp(log + size), m), exp(np.exp(log - size), m)
    elif name == "smooth_and_lazy_moving_average":
        center = wma(c, w)
        width = p("multiplier") * deviation(c, w)
        filtered = np.where(np.isnan(center), c, np.clip(c, center - width, center + width))
        out = swing(wma(wma(filtered, n), m))
    elif name == "normalized_volume_pressure":

        def force(x):
            return exp(x * v / (exp(x, n) * exp(v, n)), m)

        buy = force(c - low_price_value)
        sell = force(h - c)
        out = buy, sell, buy - sell
    elif name == "pi_cycle_top":
        slow = window(c * 2, p("slow"))
        fast = window(c, p("fast"))
        out = slow, fast, up(fast - slow)
    elif name == "strat_candles":
        h, low_price_value = h.round(9), low_price_value.round(9)
        a = h - lag(h, p("lag"))
        b = low_price_value - lag(low_price_value, p("lag"))
        out = (a < 0) & (b > 0), (a > 0) & (b < 0), (a > 0) & (b > 0), (a < 0) & (b < 0)
    elif name == "luminous_mean_reversion_channels":
        step = atr(n) * p("multiplier")
        base = np.full(len(c), c[0])
        width = np.zeros(len(c))
        for i in range(1, len(c)):
            distance = c[i] - base[i - 1]
            move = step[i] if abs(distance) > step[i] else 0
            base[i] = base[i - 1] + np.sign(distance) * move
            width[i] = move or width[i - 1]
        out = base + width, base, base - width, up(c - (base - width)), up((base + width) - c)
    elif name == "mean_deviation_detector":
        out = (100 * (2 * c / (window(c, p("fast")) + exp(c, p("slow"))) - 1),)
    elif name == "volatility_compression_breakout":
        mid = window(c, n)
        distance = atr(14) * p("multiplier")
        top = mid + distance
        bottom = mid - distance
        limit = deviation(c, n)
        bias = c - exp(c, p("trend_length"))
        out = (
            mid,
            top,
            bottom,
            top + limit,
            bottom - limit,
            up(bias) & (h > top + limit),
            up(-bias) & (low_price_value < bottom - limit),
        )
    elif name == "williams_pro_go":
        out = window(c - o, n), window(o - lag(c), n)
    elif name == "trendilo_lsma":
        x = exp((h + low_price_value) / 2, m)
        weights = np.linalg.pinv(np.column_stack([np.arange(1 - n, 1), np.ones(n)]))[1]
        y = window(x, n, lambda block, axis: block @ weights)
        line = (y + hull(x, p("hull"))) / 2
        out = line, line - lag(line)
    elif name == "hull_trend_continuation":
        x = (h + low_price_value) / 2
        basis = hull(x, n)
        fast = hull(c, p("fast"))
        width = p("multiplier") * deviation(x, n)
        upper = basis + width
        lower = basis - width
        a = deviation(upper, n) * p("multiplier") / p("reduction")
        b = deviation(lower, n) * p("multiplier") / p("reduction")
        out = (
            basis,
            fast,
            upper,
            lower,
            upper + a,
            upper - a,
            lower + b,
            lower - b,
            up(c - fast) & (basis > lag(basis)),
            up(fast - c) & (basis < lag(basis)),
        )
    elif name == "momentum_bias_index":
        x = (c - lag(c, n)) * 100 / exp(h - low_price_value, n)

        def pressure(x):
            return np.maximum(hull(window(np.maximum(x, 0), p("bias"), np.sum), m), 0)

        a = pressure(x)
        b = pressure(-x)
        avg = (a + b) / 2
        limit = exp(avg, w) + p("multiplier") * deviation(avg, w)

        def peak(x, y):
            return up(lag(x) - x) & (x > limit) & (x > y)

        out = a, b, limit, peak(b, a), peak(a, b)
    elif name == "redk_slow_smooth_average":
        middle = int(n / 3 + 0.5)
        first = int((n - middle) / 2 + 0.5)
        out = swing(wma(wma(wma(c, first), middle), n - middle - first) if n > 2 else c)
    elif name == "absorption_bubbles":
        score = v / deviation(v, n)
        mid = (h + low_price_value) * 0.5
        eligible = score >= p("threshold")
        out = score, eligible & (mid <= o) & (mid <= c), eligible & (mid >= o) & (mid >= c)
    elif name == "uhl_ma_crossover":

        def correct(source):
            y = np.empty(len(c))
            variance = deviation(c, n) ** 2 * p("multiplier")
            for i, goal in enumerate(source):
                last = y[i - 1] if i and np.isfinite(y[i - 1]) else c[i]
                gap = goal - last
                y[i] = (
                    np.nan
                    if not np.isfinite(goal)
                    else goal - variance[i] / gap
                    if gap**2 > variance[i] and i and np.isfinite(y[i - 1])
                    else last
                )
            return y

        avg = correct(window(c, n))
        stop = correct(c)
        out = avg, stop, up(stop - avg), up(avg - stop)
    elif name == "momentum_weighted_bands":
        x = strength(c, n)
        residual = exp(x - exp(x, n), n)
        rank = window(
            residual,
            w + 1,
            lambda a, axis: np.where(
                np.isnan(a).any(axis=1), np.nan, (a[:, :-1] <= a[:, [-1]]).mean(axis=1)
            ),
        )
        center = exp(c, p("basis_length"))
        width = deviation(center, p("deviation_length")) * np.interp(
            rank, [0, 1], [p("minimum"), p("maximum")]
        )
        out = (
            center + width,
            center,
            center - width,
            sign_state(c - center > width, center - c > width),
        )
    else:
        raise KeyError(name)
    return pd.DataFrame(dict(zip(case["outputs"], out, strict=True)), index=bars.index)
