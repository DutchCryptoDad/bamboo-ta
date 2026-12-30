"""Independent array calculations for Expansion 005 on complete positive candles."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from tools.expansion_004_reference import (
    lag as L,
    window as M,
    extreme as H,
    up as U,
    market as base_market,
)

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_005.json").read_text()
)


def market():
    frame = base_market()
    return frame


def S(x, n):
    return M(x, n, np.std)


def B(x, n):
    return H(x, n, False)


def hull_array(x, n):
    def wma(x, width):
        weights = np.arange(1, width + 1)
        return M(x, width, lambda block, axis: np.average(block, axis=axis, weights=weights))

    return wma(2 * wma(x, max(1, n // 2)) - wma(x, n), int(np.sqrt(n)))


@np.errstate(divide="ignore", invalid="ignore")
def reference(bars, name, alternate):
    case = CASES[name]
    params = case["defaults"] | (case["alternate"] if alternate else {})
    o, h, low_price_value, c, v = [
        bars[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume")
    ]
    if name == "rolling_pivot_range":

        def formula(length):
            a = L((h + low_price_value + c) / 3, length)
            b = L((h + low_price_value) / 2, length)
            u = a + (a - b)
            x = c > u
            y = c < b
            return (a, u, b, x & (L(x) == 1), y & (L(y) == 1))

    if name == "triple_average_entries":

        def formula(fast, slow, filter_length):
            a = M(c, fast)
            b = M(c, slow)
            f = M(c, filter_length)
            return (
                U(c - b) | U(c - a) & (a >= b),
                U(b - c) | U(a - c) & (a <= b),
                U(c - f),
                U(f - c),
            )

    if name == "box_retracement":

        def formula(length):
            a = H(c, length)
            b = B(c, length)
            return tuple((a * k + (1 - k) * b for k in (0.5, 0.786, 0.618, 0.382, 0.214)))

    if name == "gary_oscillator":

        def formula(length):
            return (100 * M(v * v * (c - o) / (c + o), length) / M(v, length),)

    if name == "slow_stochastic_exits":

        def formula(length, smooth):
            b = B(low_price_value, length)
            a = 100 * (c - b) / (H(h, length) - b)
            d = M(a, smooth)
            s = M(d, smooth)
            return (a, d, s, U(s - 20), U(80 - s))

    if name == "breakeven_failure":

        def formula(length, percent):
            a = c - c * percent / 100
            b = L(a, length)
            return (a, b, c < b)

    if name == "open_close_trigger":

        def formula(length):
            a = M(o, length)
            b = M(c, length)
            return (a, b, U(b - a), U(a - b))

    if name == "vulture_bands":

        def formula(length, inner, outer):
            x = v / (h - low_price_value)
            a = M(x, length)
            s = S(x, length)
            return (x, a, a + inner * s, a - inner * s, a + outer * s, a - outer * s)

    if name == "spread_deviation_bands":

        def formula(length, inner, outer):
            x = h - low_price_value
            a = M(x, length)
            s = S(x, length)
            return (x, a, a + inner * s, a - inner * s, a + outer * s, a - outer * s)

    if name == "fibonacci_deviation_bands":

        def formula(length, multiplier):
            a = M(c, length)
            b = S(c, length) * multiplier
            return (a, a + 0.382 * b, a + 0.618 * b, a + b, a - 0.382 * b, a - 0.618 * b, a - b)

    if name == "urika_relative_price":

        def formula(length):
            x = c - M(c, length)
            return (x, np.round(abs(x), 9) < np.round(abs(L(x)), 9), U(x), U(-x))

    if name == "slope_vortex":

        def formula(length):
            a = H(h, length)
            b = B(low_price_value, length)
            return ((c - b) / length, (a - c) / length, (a - b) / (2 * length))

    if name == "moving_average_divergence":

        def formula(short, medium, long):
            return (c - M(c, short), M(c, medium) - M(c, short), M(c, long) - M(c, medium))

    if name == "current_band_crossings":

        def formula(length, multiplier):
            a = M(c, length)
            b = S(c, length) * multiplier
            x = c - a
            y = L(c) - a
            return (
                a,
                a + b,
                a - b,
                a + b * 2,
                a - b * 2,
                (y < 0) & (x > 0),
                (y > 0) & (x < 0),
                (y < b) & (x > b),
                (y > -b) & (x < -b),
            )

    if name == "hammer_range_signals":

        def formula(length, volume_length, volume_factor):
            r = h - low_price_value
            a = np.where(c > o, o - low_price_value, c - low_price_value)
            b = np.where(c > o, h - c, h - o)
            x = (a > r * 0.4) & (a > b) & (low_price_value == B(low_price_value, length))
            z = r >= L(r)
            return (x & z, x & ~z, v > L(M(v, volume_length)) * volume_factor)

    if name == "alligator_reclaim":

        def formula(jaw, teeth, lips):
            a, b, d = [M(h + low_price_value, k) / 2 for k in (jaw, teeth, lips)]
            return (
                a,
                b,
                d,
                (a > b) & (b > d) & (L(c) < L(b)) & (c > b),
                (a < b) & (b < d) & (L(c) > L(b)) & (c < b),
            )

    if name == "support_resistance_crossings":

        def formula(length, percent):
            a = H(h, length) * (100 - percent) / 100
            b = B(low_price_value, length) * (100 + percent) / 100
            return (a, b, U(c - b), U(a - c))

    if name == "fibonacci_range_signals":

        def formula(length):
            a = H(h, length)
            b = B(low_price_value, length)
            x = 0.382 * a + 0.618 * b
            y = 0.618 * a + 0.382 * b
            return (x, (a + b) / 2, y, U(c - y), U(x - c))

    if name == "volatility_meter":

        def formula(length, smooth):
            a = M(abs(c - L(c)), length)
            return (a, M(a, smooth))

    if name == "oscillating_snake":

        def formula(length):
            a = np.where(h > L(h), h - L(h), 0)
            b = np.where(
                low_price_value < L(low_price_value), low_price_value - L(low_price_value), 0
            )
            return (M(a, length), M(b, length), M(a + b, length) / 2)

    if name == "strict_fractals":

        def formula(length):
            a = L(h, length // 2)
            b = L(low_price_value, length // 2)
            return (
                (a > H(h, length // 2)) & (a > L(H(h, length // 2), length // 2 + 1)),
                (b < B(low_price_value, length // 2))
                & (b < L(B(low_price_value, length // 2), length // 2 + 1)),
            )

    if name == "stochastic_distance":

        def formula(length):
            a = B(low_price_value, length)
            k = 100 * (L(c) - a) / (H(h, length) - a)
            d = (L(k) + L(k, 2) + L(k, 3)) / 3
            return (k, d, k - d)

    if name == "relative_range_zones":

        def formula(length, smooth, upper, middle, lower):
            x = 100 * (1 - low_price_value / h)
            return (M(x, smooth),) + tuple((M(x, length) * k for k in (upper, middle, lower)))

    if name == "historical_volatility_cross":

        def formula(fast, slow, annualization):
            x = np.log(c / L(c))
            a = S(x, fast) * 100 * np.sqrt(annualization)
            b = S(x, slow) * 100 * np.sqrt(annualization)
            return (a, b, U(a - b), U(b - a))

    if name == "high_low_cloud":

        def formula(length, short, medium, long):
            a = M(h + low_price_value, length) / 2
            return (a,) + tuple(
                (
                    a + sign * (H(h, k) - B(low_price_value, k))
                    for sign in (1, -1)
                    for k in (short, medium, long)
                )
            )

    if name == "smoothed_volume_roc":

        def formula(length, smooth):
            a = (v / L(v, length) - 1) * 100
            return (a, M(a, smooth))

    if name == "range_return_signals":

        def formula(length):
            a = M(c, length, np.max)
            b = M(c, length, np.min)
            m = (a + b) / 2
            return (
                a,
                b,
                m,
                (L(h) >= L(a)) & (h < a),
                (L(low_price_value) <= L(b)) & (low_price_value > b),
                U(c - m),
                U(m - c),
            )

    if name == "price_delta_signals":

        def formula(positive_delta, negative_delta):
            a = c - L(c)
            return (a, c >= L(c) + positive_delta, c <= L(c) - negative_delta)

    if name == "candle_pivot_stops":

        def formula(length):
            a, b, d = [L(x, length) for x in (h, low_price_value, c)]
            p = (a + b + d) / 3
            r = np.maximum.reduce([a - b, a - d, b - d])
            return (p, p + r, p - r)

    if name == "rolling_volume_peak":

        def formula(length):
            a = M(v, length, np.max)
            return (a, v >= a)

    if name == "volume_flag":

        def formula(multiple):
            return (L(v), v - multiple * L(v) > 0)

    if name == "hull_spread_oscillator":

        def formula(fast, slow):
            x = (h + low_price_value) / 2
            return (hull_array(x, fast) - hull_array(x, slow),)

    if name == "candle_trigrams":

        def formula(spacing):
            a = np.where(c > o, 1.0, np.where((c < o) | (low_price_value < h), 0.0, np.nan))
            code = 4 * L(a, 2 * spacing) + 2 * L(a, spacing) + a
            return tuple((code == n for n in (7, 0, 4, 2, 1, 3, 5, 6)))

    if name == "fibonacci_volatility_bands":

        def formula(multiplier):
            periods = (5, 8, 13, 21, 34, 55, 89, 144)
            return tuple(
                (
                    np.mean([M(x, k) + sign * multiplier * S(x, k) for k in periods], axis=0)
                    for x, sign in ((h, 1), (low_price_value, -1))
                )
            )

    if name == "harmonic_system":

        def formula(length):
            x = 1 / L(c)
            stages = []
            for _ in range(6):
                x = M(x, length)
                stages.append(1 / x)
            a, b, d, e, f, g = stages
            return (
                a,
                b,
                d,
                e,
                f,
                g,
                6 / sum((1 / t for t in stages)),
                U(np.min(stages[:3], axis=0) - np.max(stages[3:], axis=0)),
                U(np.maximum(d, e) - np.minimum(a, b)),
            )

    if name == "dual_fibonacci_ranges":

        def formula(long, short):
            return tuple(
                (
                    (B(o, n) * (1000 - j) + H(c, n) * j) / 1000
                    for n in (long, short)
                    for j in (0, 114, 236, 382, 500, 618, 786, 1000)
                )
            )

    if name == "triple_fibonacci_zones":

        def formula(short, medium, long):
            return tuple(
                (
                    B(low_price_value, n) * (1 - k) + H(h, n) * k
                    for n in (short, medium, long)
                    for k in (0.618, 0.382)
                )
            )

    if name == "range_reentry_signals":

        def formula(length, multiplier):
            a = M(c, length)
            x = S(c, length) * multiplier
            return (a, a + x, a - x, U(c - a + x), U(a + x - c))

    if name == "candle_details":

        def formula(length):
            return tuple(
                (
                    M(x, length)
                    for x in (
                        np.where(c >= o, h - c, h - o),
                        abs(c - o),
                        np.where(c >= o, o - low_price_value, c - low_price_value),
                    )
                )
            )

    if name == "extreme_engulfing":

        def formula(length, factor):
            p = L(c)
            q = L(o)
            a = abs(c - o) / factor >= abs(p - q)
            b = a & (p < q) & (c > q)
            s = a & (p > q) & (c < q)
            lo = p <= B(c, length)
            hi = p >= H(c, length)
            return (b, s, lo, hi, lo & b, hi & s)

    return pd.DataFrame(
        dict(zip(case["outputs"], formula(**params), strict=True)), index=bars.index
    )
