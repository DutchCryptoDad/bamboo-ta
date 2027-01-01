"""Independent array checks for the numerical Pine profiles, on complete positive candles."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools.expansion_004_reference import extreme, lag, up, window
from tools.expansion_006_reference import (
    deviation,
    exp,
    hull,
    low,
    sign_state,
    strength,
    wma,
)
from tools.expansion_008_reference import (
    age,
    complete_high,
    complete_low,
    held,
    pivots,
    rising,
    seeded,
    wild,
)
from tools.expansion_008_reference import market as base_market

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_009.json").read_text()
)


def market():
    # A two-decimal auction tick also keeps plateau comparisons unambiguous in PineTS.
    data = base_market().round(2)
    # Constant range and tiny close moves exercise the low acceleration and quiet spread gate.
    data.iloc[:19, :4] = [100, 101, 99, 100]
    data.iloc[:19, 3] += (np.arange(19) % 4) * 0.01
    # Construct large breakouts alternating with one or two collecting bars.
    for i, direction, count in [(1010, 1, 1), (1070, -1, 1), (1130, 1, 2), (1190, -1, 2)]:
        for j in range(i - 31, i):
            data.iloc[j, :4] = [100, 101, 99, 100]
        impulse = 100 + direction * 40
        data.iloc[i, :4] = [100, max(101, impulse + 1), min(99, impulse - 1), impulse]
        for j in range(1, count + 1):
            data.iloc[i + j, :4] = [impulse, impulse + 1, impulse - 1, impulse]
        trigger = impulse + direction * 6
        data.iloc[i + count + 1, :4] = [trigger, trigger + 1, trigger - 1, trigger]
    return data


def relative(x, y):
    return x / np.where(y == 0, np.nan, y)


def linear(x, n):
    # Independent ordinary least squares via the pseudoinverse.
    basis = np.column_stack([np.ones(n), np.arange(n)])
    weights = basis[-1] @ np.linalg.pinv(basis)
    return window(x, n, lambda block, axis: block @ weights)


def previous(x, n=1):
    return np.r_[np.zeros(min(n, len(x)), bool), x[:-n]]


def duration(mask):
    values = []
    value = 0
    for yes in mask:
        value = value + 1 if yes else 0
        values.append(value)
    return np.array(values)


def position(x, h, low_price_value, n):
    bottom = low(low_price_value, n)
    return relative(x - bottom, extreme(h, n) - bottom) * 100


def stoch_momentum(x, n):
    floor = low(x, n)
    width = extreme(x, n) - floor
    return 100 * relative(x - floor, np.where(np.round(width, 9) > 0, width, np.nan))


def reference(bars, name, alternate=False):
    """Countercheck the dense profile with independent windows and scalar recurrences."""
    case = CASES[name]
    p = {**case["defaults"], **(case["alternate"] if alternate else {})}
    o, h, low_price_value, c, v = [
        bars[key].to_numpy(dtype=float) for key in ["open", "high", "low", "close", "volume"]
    ]
    n, m, s, t, z = (*p.values(), None, None, None, None, None)[:5]
    prior = lag(c)
    high = np.fmax(h, prior)
    floor = np.fmin(low_price_value, prior)
    tr = high - floor
    tp = (h + low_price_value + c) / 3
    midpoint = (h + low_price_value) * 0.5
    body = np.abs(c - o)
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - low_price_value
    pick = np.where
    with np.errstate(divide="ignore", invalid="ignore"):
        if name == "vpa_volume":
            score = linear(window(c, 5), 40) - lag(linear(c, 40), 3)
            ratio = np.round(
                pick(
                    c == low_price_value,
                    wma(h - c, 30),
                    (h - low_price_value) / (c - low_price_value),
                ),
                9,
            )
            higher, lower_close = c > prior, c < prior
            active = v > lag(v)
            bull = (
                (higher & ((low_price_value > lag(low_price_value)) & (ratio < 2) | active))
                | (lower_close & (v < lag(v)))
            ) & (score > 0)
            bear = (
                (lower_close & ((ratio > 2) | active))
                | (
                    higher
                    & ((ratio > 2) | ((low_price_value < lag(low_price_value)) & (ratio < 2)))
                )
            ) & (score < 0)
            result = window(v, n), score / 3, bull, bear
        elif name == "hi_lo_trend_bars":
            result = extreme(c, n) - s, low(c, m) - t
        elif name == "close_floor_position_size":
            x = low(c, n)
            result = x, np.floor(relative(m * s / 100, c - x) * 1e5 + 0.5) / 1e5
        elif name == "pivot_crossover":
            x = lag(tp, n)
            result = tp, x, lag(tp, 2 * n), up(tp - x), up(x - tp)
        elif name == "power_bar_ratio":
            x = extreme(lag(h, m), n) - low(lag(low_price_value, m), n)
            result = x, relative(abs(c - lag(c, m)), x)
        elif name == "volume_balance":
            x = n * (upper + lower)
            a, b = x + np.maximum(0, c - o), x + np.maximum(0, o - c)
            buy, sell = (pick(a + b > 0, v * component / (a + b), 0) for component in (a, b))
            result = buy, sell, buy - sell
        elif name == "deltalex":
            x = relative(c - prior, extreme(abs(c - prior), n))
            result = x, x * v * relative(pick(c > prior, c - floor, high - c), tr)
        elif name == "close_trend_stochastic":
            x = window(position(c, c, c, n), m)
            result = x, x > 60, x < 40
        elif name == "crash_finder":
            result = n * (c / low_price_value - 1), n * (h / o - 1)
        elif name in ("momentum_flow_stochastic", "pro_stochastics", "saint_stochastic_alerts"):
            raw = position(c, h, low_price_value, n)
            if name == "momentum_flow_stochastic":
                raw[: n - 1] = np.nan
                raw = held(raw)
            x = window(raw, m)
            y = window(x, s)
            if name == "momentum_flow_stochastic":
                result = x, y, y >= lag(y), abs(y - 50) <= 5
            elif name == "pro_stochastics":
                result = x, y, (x > y) & (x < 20), (x < y) & (x > 80)
            else:
                result = x, y, up(x - 80), up(20 - x), up(x - y) | up(y - x)
        elif name == "top_bottom_age":
            x = age(
                (low_price_value < lag(low(low_price_value, n)))
                & (low_price_value <= lag(low(low_price_value, n), n))
            )
            y = age((h > lag(extreme(h, n))) & (h >= lag(extreme(h, n), n)))
            result = x, y, up(x - y), up(y - x)
        elif name == "fibonacci_wick_rejection":
            a, b = low(c, n), extreme(c, n)
            levels = np.array([a + (b - a) * r for r in (0.236, 0.382, 0.5, 0.618, 0.764)])
            result = (
                a,
                b - a,
                ((low_price_value <= levels) & (levels < np.minimum(c, o))).any(axis=0),
                ((h >= levels) & (levels > np.maximum(c, o))).any(axis=0),
            )
        elif name == "smart_regression_signals":
            x = linear(c, n)
            y = x + m * deviation(c, n)
            q = 2 * x - y
            result = x, y, q, up(c - x), up(x - c), up(h - y), up(q - low_price_value)
        elif name == "ma_deviation_rate":
            x = 100 * (c / window(c, n) - 1)
            result = x, up(x - m), up(-m - x)
        elif name == "swing_filter_ndos":
            result = (50 * (1 + relative(c - lag(c, n), extreme(c, n) - low(c, n))),)
        elif name == "trend_zone_averages":
            a, b, d = [window(c, k) for k in [n, m, s]]
            x = (c > a) & (a > b) & (b > d)
            y = (c < a) & (a < b) & (b < d)
            result = a, b, d, x, y, rising(x), rising(y)
        elif name == "profit_trailing_stop":
            u = wild(tr, m)
            a, b = extreme(low_price_value, n) - u, low(h, n) + u
            x, y = lag(tp) + s * u, lag(tp) - s * u
            result = a, b, x, y, up(c - a), up(b - c), up(c - x), up(y - c)
        elif name == "relative_volume_breakout":
            a = window(v, n)
            x = v / lag(a)
            result = (
                x,
                (x >= 1.5) & (x < m),
                x >= m,
                (x >= m) & (body / o > 0.02),
                (v > 1.8 * a) & (lag(v) < 1.2 * a),
            )
        elif name in ("zero_lag_lsma_turns", "mac_zlsma"):
            a = linear(c, n)
            x = a + (a - linear(a, n))
            if name == "zero_lag_lsma_turns":
                result = x, rising(x > lag(x)), rising(x < lag(x))
            else:
                y = window(x, m)
                result = x, y, up(x - y), up(y - x)
        elif name == "lumina_trend_channel":
            a = window(c * v, n, np.sum) / window(v, n, np.sum)
            b = s * wild(tr, m)
            result = a, a + b, a - b, up(c - a - b), up(a - b - c)
        elif name == "dip_buyer_levels":
            a = extreme(h, n)
            result = a, a * (1 - m / 100), a * (1 - s / 100), a * (1 - t / 100)
        elif name == "price_exhaustion":
            x = exp(c, n) - exp(c, m)
            y = window(position(c, h, low_price_value, t), z)
            result = x, y, relative(x * y, wild(tr, s))
        elif name == "double_donchian_pullback":
            a, b = complete_high(h, n), complete_low(low_price_value, n)
            x, y = complete_high(h, m), complete_low(low_price_value, m)
            result = (
                a,
                b,
                x,
                y,
                (low_price_value == b) & (low_price_value != y),
                (h == a) & (h != x),
                h == x,
                low_price_value == y,
            )
        elif name == "bull_bear_strength":
            x = c - window(c, n)
            y = (exp(c, m) - h) + (exp(c, s) - low_price_value)
            result = x, y, up(x - y), up(y - x)
        elif name == "days_drop":
            x = 100 * (lag(h, n) / c - 1)
            result = x, x > 2.5, x > 4, x > 6
        elif name == "squid_channel":
            x = c
            for _ in range(5):
                x = wma(x, n)
                n, m = m, n + m
            a, b = window(x, n), s * deviation(x, n)
            result = (
                wma(x, n),
                a + b,
                a - b,
                rising(((a + b) > lag(a + b)) & ((a - b) < lag(a - b))),
            )
        elif name == "marsi":
            y = strength(c, n)
            a = window(y, m)
            result = a, window(y, s), np.fmax(a, 70), np.fmin(a, 30)
        elif name == "aegis_prime_flow":
            delta = tp - seeded(tp, n)
            x = seeded(relative(delta, 0.015 * seeded(abs(delta), n)), m)
            y = window(x, 4)
            result = x, y, window(x, 10), up(x - y) & (x < -50), up(y - x) & (x > 50)
        elif name == "compact_range_breakout":
            a, b = extreme(c, n), low(c, n)
            x = 1 - b / a
            result = a, b, x, (a == c) & (x <= m) & (v >= s * lag(v))
        elif name == "strat_inside_sequences":
            a = h - lag(h, n)
            b = low_price_value - lag(low_price_value, n)
            x = (a < 0) & (b > 0)
            y = ((a > 0) & (b >= 0)) | ((a <= 0) & (b < 0))
            d = (a > 0) & (b < 0)
            result = x, y, d, x & previous(d), x & previous(y), x & previous(x)
        elif name == "engulfing_band_trend":
            x = exp(c, m)
            y = window(c, n)
            d = s * deviation(c, n)
            result = (
                x,
                y + d,
                y - d,
                ((c > x) | (prior > lag(x))) & (c >= lag(o)) & (prior < lag(o)),
                ((c < x) | (prior < lag(x))) & (c <= lag(o)) & (prior > lag(o)),
            )
        elif name == "num_day_strength_index":
            x = position(c, c, c, n)
            result = x, up(x - 50), up(50 - x)
        elif name == "liquidity_flow_zones":
            a = held(pivots(h, n, n))
            b = -held(pivots(-low_price_value, n, n))
            x = wild(tr, m) * s
            result = a, b, (b - low_price_value > x) & (c > b), (h - a > x) & (c < a)
        elif name == "midpoint_oscillation":
            x, y = [100 * (1 - lag(midpoint, k) / midpoint) for k in (n, m)]
            result = x, y, window(y, 5), window(extreme(y, s), 10), window(low(y, s), 10)
        elif name == "engulfing_strength":
            a = seeded(c, n)
            grade = np.zeros(len(c))
            for i in range(1, len(c)):
                if (
                    c[i - 1] < o[i - 1]
                    and o[i] <= c[i - 1]
                    and c[i] > o[i - 1]
                    and min(c[i], o[i]) > a[i]
                ):
                    if c[i] < h[i - 1]:
                        grade[i] = 1
                    if c[i] > h[i - 1]:
                        grade[i] = 2 if o[i] == c[i - 1] else 3
                if (
                    c[i - 1] > o[i - 1]
                    and o[i] >= c[i - 1]
                    and c[i] < o[i - 1]
                    and max(c[i], o[i]) < a[i]
                ):
                    if c[i] > low_price_value[i - 1]:
                        grade[i] = -1
                    if c[i] < low_price_value[i - 1]:
                        grade[i] = -2 if o[i] == c[i - 1] else -3
            result = a, grade
        elif name == "return_volatility_volume":
            x = 100 * (c - prior) / prior
            result = x, s * deviation(x, n), v / window(v, m)
        elif name == "atr_expansion_direction":
            a = exp(c, n)
            b = wild(tr, m)
            x = s * window(b, m)
            result = a, b, x, (b > x) & (c > a), (b > x) & (c < a)
        elif name == "multi_band_breakout":
            unit = wild(tr, n) * t
            a = exp(extreme(h, n) + unit, n)
            b = exp(low(low_price_value, n) - unit, n)
            x = (a + b) * 0.5
            y = exp(x, s)
            result = (
                a,
                b,
                x,
                y,
                up(x - y) & (a >= lag(extreme(a, m))) & (c > y),
                up(y - x) & (b <= lag(low(b, m))) & (c < y),
            )
        elif name == "trap_car_extremes":
            x = window(stoch_momentum(strength(c, n), m), s)
            result = x, window(x, t), np.round(x, 9) == 0, np.round(x, 9) == 100
        elif name == "three_four_bar_plays":
            size = h - low_price_value
            large = (size > wild(tr, n) * s) & (body >= 0.7 * size)
            flags = []
            for count in (2, 3):
                for side in (1, -1):
                    matches = np.zeros(len(c), bool)
                    for j in np.flatnonzero(large):
                        end = j + count
                        if j < m or end >= len(c):
                            continue
                        if side * c[j] <= max(
                            side * (h if side == 1 else low_price_value)[j - m : j]
                        ):
                            continue
                        if side * c[end] <= max(side * c[j:end]) or side * h[end] <= max(
                            side * h[j:end]
                        ):
                            continue
                        if all(
                            size[k] < size[j] / 2
                            and side * (low_price_value if side == 1 else h)[k]
                            > side * c[j] - size[j] / 2
                            and side * c[k] <= side * c[j] + 0.1 * size[j]
                            for k in range(j + 1, end)
                        ):
                            matches[end] = True
                    flags.append(matches)
            result = large, *flags
        elif name == "short_cycle_rollover":
            x = extreme(c, n)
            result = x, low(c, n), up(x - c)
        elif name == "close_location_pressure":
            x = pick(h == low_price_value, 0, v * (c - low_price_value) / (h - low_price_value))
            y = pick(h == low_price_value, 0, v * (h - c) / (h - low_price_value))
            result = window(x, n, np.sum), window(y, n, np.sum), x - y
        elif name == "edward_dynamic_channel":
            a = complete_high(h, n)
            b = complete_low(low_price_value, n)
            x = seeded(c, m)
            unit = wild(tr, s) * t
            result = a, b, x, (c - lag(a) > unit) & (c > x), (lag(b) - c > unit) & (c < x)
        elif name == "luminous_breakout_matrix":
            x = pick(
                h == low_price_value, 0, v * (2 * c - h - low_price_value) / (h - low_price_value)
            )
            y = window(v, 20) + m * deviation(v, 20)
            result = x, seeded(x, n), y, v > y
        elif name == "directional_candle_streaks":
            x = duration(c > prior)
            y = -duration(c < prior)
            result = x, y, window(x, n), window(y, n)
        elif name == "dominant_directional_atr":
            a = wild(pick(c > prior, tr, 0), n)
            b = wild(pick(c < prior, tr, 0), n)
            x = pick(a >= b, a, -b)
            y = seeded(x, m)
            result = a, b, x, y, complete_high(y, s), complete_low(y, s)
        elif name == "cdc_rsi_divergences":
            score = strength(c, m)
            x = held(pivots(c, n, n))
            y = -held(pivots(-c, n, n))
            higher = x > lag(x)
            lower_low = y < lag(y)
            a = held(pick(np.isfinite(pivots(c, n, n)), lag(score, n), np.nan))
            b = held(pick(np.isfinite(pivots(-c, n, n)), lag(score, n), np.nan))
            result = (
                x,
                y,
                higher,
                lower_low,
                lower_low & (lag(b) < 30) & (b > lag(b)),
                higher & (lag(a) > 70) & (a < lag(a)),
            )
        elif name == "ict_session_accumulation":
            result = np.cumsum(np.r_[n, c[:-1] - o[1:]]), np.cumsum(np.r_[0, c[1:] - o[1:]])
        elif name == "long_wick_trial":
            a, b = [exp(h - low_price_value, k) - wild(tr, k) for k in (n, m)]
            unit = wild(tr, n)
            smooth = exp(c, 21)
            residual = smooth - exp(smooth, 55)
            acceleration = exp(sum(residual - lag(residual, k) for k in (2, 3, 4, 5)) / 4, 3)
            spread = 0.75 * a + 0.25 * lag(a, s)
            strong = abs(acceleration) > 0.08 * unit
            calm = abs(acceleration) < 0.08 * unit
            unusual = (calm & (abs(spread) > 0.025 * unit)) | (spread > 0.075 * unit)
            result = (
                a,
                b,
                (a + lag(a, s)) * 0.5,
                (b + lag(b, s)) * 0.5,
                strong,
                unusual,
                spread < -0.05 * unit,
                calm & (abs(spread) < 0.025 * unit),
            )
        elif name == "year_price_extremes":
            x = extreme(h, n)
            y = low(low_price_value, n)
            result = x, y, (x + y) / 2
        elif name == "strict_fractal_levels":
            peaks = np.full(len(c), np.nan)
            bases = peaks.copy()
            for i in range(4 * n, len(c)):
                top = h[i - 4 * n : i + 1 : n]
                bottom = low_price_value[i - 4 * n : i + 1 : n]
                if top[0] < top[1] < top[2] > top[3] > top[4]:
                    peaks[i] = top[2]
                if bottom[0] > bottom[1] > bottom[2] < bottom[3] < bottom[4]:
                    bases[i] = bottom[2]
            result = (
                held(peaks),
                held(bases),
                (held(peaks) + held(bases)) / 2,
                np.isfinite(peaks),
                np.isfinite(bases),
            )
        elif name == "vsa_volume_spread":
            x = exp(c - o, n) * relative(v, lag(v))
            y = exp(x, m)
            result = x, y, up(y), up(-y)
        elif name == "fractal_extension_anchors":
            x = held(pivots(h, n, n))
            y = -held(pivots(-low_price_value, n, n))
            result = x, y, np.isfinite(pivots(h, n, n)), np.isfinite(pivots(-low_price_value, n, n))
        elif name == "historical_close_extremes":
            result = lag(extreme(c, n), m), lag(low(c, n), m)
        elif name == "bang_for_buck":
            x = (s / 100) * window(tr, n) / c
            result = x, extreme(x, m), low(x, m)
        elif name == "atr_tail_bands":
            x = relative(upper - lower, wild(tr, n))
            y = window(x, m)
            a = s * deviation(x, m)
            result = x, y, y + a, y - a
        elif name == "aura_squeeze":
            a = seeded(c, n)
            x = m * deviation(c, n)
            y = s * seeded(tr, n)
            result = a, x, y, x < y, previous(x < y) & (x >= y)
        elif name == "dual_center_squeeze":
            d = tr.copy()
            d[0] = np.nan
            a = window(c, n)
            b = exp(c, n)
            x = m * deviation(c, n)
            y = s * exp(d, n)
            result = (b + y) - (a + x), (a - x) - (b - y), (b + y >= a + x) & (a - x >= b - y)
        elif name == "jxmodi_cross":
            x = strength(c, n)
            y = window(x, m)
            a = np.round(x - y, 9)
            result = x, y, (a > 0) & (lag(a) < 0), (a < 0) & (lag(a) > 0)
        elif name == "gedhusek_trend_fibonacci":
            x = low(c, n)
            y = extreme(c, n)
            result = 0.618 * x + 0.382 * y, 0.382 * x + 0.618 * y, wma(c, m)
        elif name == "buy_hold_entry_filter":
            a = exp(c, n)
            x = c - a
            y = exp(c, m) - exp(c, s)
            result = a, x, y, (x <= t) & (x >= lag(x)) & (y <= 0)
        elif name == "fibonacci_ghost_cloud":
            periods = [n, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377]
            result = tuple(np.mean([op(h, k) for k in periods], axis=0) for op in (extreme, low))
        elif name == "tema_wma_retest":
            x = exp(c, n)
            y = exp(x, n)
            a = 3 * x - 3 * y + exp(y, n)
            b = wma(c, m)
            result = (
                a,
                b,
                (low_price_value <= b) & (h >= b) & (a > b),
                (low_price_value <= b) & (h >= b) & (a < b),
            )
        elif name == "donchian_extreme_age":
            a = extreme(h, n)
            b = low(low_price_value, n)
            x = age(h == a)
            y = age(low_price_value == b)
            result = (
                (a + b) / 2,
                x,
                y,
                pick(x < y, 1, pick(y < x, 2, 0)),
                up(c - (a + b) / 2),
                up((a + b) / 2 - c),
            )
        elif name == "aura_volume_delta":
            x = seeded(np.sign(c - o) * v, n)
            y = seeded(x, m)
            result = x, y, up(x - y) & (x > 0), up(y - x) & (x < 0)
        elif name == "full_candle_ema_cross":
            x = exp(c, n)
            result = x, rising(h < x), rising(low_price_value > x)
        elif name == "luminous_volume_flow":
            sign = np.sign(np.round(2 * c - low_price_value - h, 9))
            x = seeded(
                v
                * (
                    (sign.clip(0, 1) + (c > o)).clip(0, 1)
                    - ((-sign).clip(0, 1) + (c < o)).clip(0, 1)
                ),
                n,
            )
            y = window(x, m)
            result = x, y, up(x - y) & (x < 0), up(y - x) & (x > 0)
        elif name == "progo":
            result = window(c - o, m), window(o / prior, n)
        elif name == "gamma_inspired_walls":
            x = seeded(c, n)
            y = s * wild(tr, m)
            result = x, x + y, x - y, rising(abs(c - x) <= y)
        elif name == "paired_support_bands":
            result = exp(c, n), window(c, 10), exp(c, m), window(c, 30)
        elif name == "matp_rsi_position":
            x = strength(c, n)
            result = (c + o) * pick(x > 50, 0.49, 0.51), exp(c, m), exp(c, s)
        elif name == "tma_residual_bands":
            x = window(window(tp, n), n)
            residual = (tp - x) ** 2
            variance = np.full(len(c), np.nan)
            k = 2 * n - 2
            if k < len(c):
                variance[k] = residual[k]
                for j in range(k + 1, len(c)):
                    variance[j] = (variance[j - 1] * 2 * n + residual[j]) / (2 * n + 1)
            y = m * np.sqrt(variance)
            result = x, x + y, x - y
        elif name == "last_extreme_bodies":
            result = (
                complete_high(h, n),
                complete_high(np.maximum(c, o), n),
                complete_low(low_price_value, n),
                complete_low(np.minimum(c, o), n),
            )
        elif name == "inside_pin_bar":
            x = (h < lag(extreme(h, n))) & (low_price_value > lag(low(low_price_value, n)))
            y = (np.maximum(upper, lower) > m * body) & (body < 0.3 * (h - low_price_value))
            result = x, y, x & y
        elif name == "webby_year_distance":
            x = extreme(h, n)
            y = 100 * (c / x - 1)
            result = x, y, np.clip(y, -m, None)
        elif name == "vpe_volume_patterns":
            active = v > lag(v)
            wide = active & (body > 0) & (body >= 0.1 * (h - low_price_value))
            doji = active & (h > low_price_value) & (body <= 0.1 * (h - low_price_value))
            result = (
                active,
                doji,
                wide
                & (lower >= n * body)
                & (upper < body)
                & (np.maximum(c, o) > h - 0.33 * (h - low_price_value)),
                wide
                & (upper >= n * body)
                & (lower < body)
                & (np.minimum(c, o) < low_price_value + 0.33 * (h - low_price_value)),
            )
        elif name == "volatility_guppy":
            x = relative(c, exp(h - low_price_value, n))
            result = x, exp(x, 21), exp(x, 24), exp(x, 200)
        elif name == "dema_rsi":
            x = exp(exp(c, n), n)
            diff = x - lag(x)
            y = 100 * wild(np.maximum(diff, 0), m) / wild(abs(diff), m)
            result = x, y, exp(y, s)
        elif name == "harkat_momentum":
            x = 200 * exp(h - low_price_value, n) / (lag(midpoint) + lag(midpoint, n))
            y = 100 * lag((h - low_price_value) / midpoint)
            result = x, y, (x + y) / 2
        elif name == "aegis_power_candles":
            a = seeded(c, n)
            b = seeded(c, m)
            d = s * wild(tr, n)
            result = (
                a + d,
                a - d,
                b,
                (c > b) & (c >= o),
                (c < b) & (c <= o),
                up(c - a - d) & (c > b),
                up(a - d - c) & (c < b),
            )
        elif name == "doda_stochastic":
            a = exp(c, n)
            x = exp(np.nan_to_num(position(a, a, a, m)), n)
            result = x, exp(x, s)
        elif name == "price_movement_factor":
            x = hull(exp(exp(c / lag(c, n), m), m), s)
            y = lag(window(x, t))
            result = x, y, x > y
        elif name == "high_low_poc":
            x = 0.5 * (extreme(h, n) + low(low_price_value, n))
            y = window(c, m)
            result = x, y, x - y
        elif name == "bandwidth_expansion_state":
            x = s * deviation(c, n) / window(c, n) * 200
            d = np.round(x - lag(x), 9)
            result = x, d, complete_high(x, m), complete_low(x, m), d >= t, d < 0
        elif name == "average_proportional_capital":
            a = c * v
            b = 80 * a / extreme(a, n)
            x = b - exp(b, n)
            result = b, x, window(x, 5), window(x, 20)
        elif name == "taylor_high_volume_filter":
            a = wild(v, n)
            b = 100 * v / a
            result = a, b, pick(b < m, 0, v)
        elif name == "webby_tightness":
            a, b = [
                np.mean([wild(tr, k) for k in periods], axis=0)
                for periods in ((3, 5, 8), (55, 89, 144))
            ]
            x = (b - a) / np.maximum(a, b)
            result = x, exp(x, n), extreme(x, m), low(x, m)
        elif name == "wick_body_averages":
            result = exp(body, n), exp(upper + lower, n)
        elif name == "price_weighted_volume_ribbon":
            result = c * v, *(exp(c * v, k) for k in (n, m, s, t))
        elif name == "hhv_llv_trend":
            a, b = extreme(h, n), low(low_price_value, n)
            x, y = extreme(h, m), low(low_price_value, m)
            result = a, b, x, y, a == x, b == y
        elif name == "ema_deviation_breaks":
            x = seeded(c, n)
            d = deviation(x, m)
            a = x + s * d
            b = x - t * d
            y = sign_state(c > a, c < b)
            result = x, a, b, y, rising(y == 1), rising(y == -1)
        elif name == "coefficient_variation_bands":
            x = window(c, n)
            d = deviation(c, m)
            a = x + s * d
            b = x - t * d
            result = x, d / x, a, b, sign_state(c > a, c < b)
        elif name == "stochastic_rmi":
            change = c - lag(c, m)
            gains = wild(np.clip(change, 0, None), n)
            losses = wild(np.clip(-change, 0, None), n)
            x = pick(losses == 0, 100, 100 - 100 / (1 + gains / losses))
            y = window(stoch_momentum(x, s), t)
            result = x, y, window(y, z)
        elif name == "price_oscillator_tr":
            x = 2 * position(c, h, low_price_value, n) - 100
            y = exp(x, m)
            result = x, y, up(x - y), up(y - x)
        elif name == "historical_volatility_stochastic":
            a = position(c, h, low_price_value, n)
            x = exp(deviation(c, t), t)
            result = window(a, m), window(a, s), np.nan_to_num(position(x, x, x, t))
        elif name == "candle_scale_comparison":
            x = window(np.clip(c - o, 0, None), n)
            y = window(np.clip(o - c, 0, None), n)
            result = x, y, np.round(x - y, 9) > 0, np.round(x - y, 9) < 0
        elif name == "normalized_momentum":
            result = []
            for k in (n, m):
                move = c - lag(c, k)
                a = low(move, k)
                b = extreme(move, k)
                result.append(pick(a == b, 0, (move - a) / (b - a)))
        else:
            raise KeyError(name)
    return pd.DataFrame(dict(zip(case["outputs"], result, strict=True)), index=bars.index)
