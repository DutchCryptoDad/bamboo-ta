"""Independent array formulas for dense, positive candles. No production helpers."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from tools.expansion_003_reference import market as base_market

CASES = json.loads(
    (Path(__file__).resolve().parents[1] / "tests/fixtures/expansion_004.json").read_text()
)


def market():
    frame = base_market()
    # Sustained ramps, reversals and flat stretches of returns exercise rare events.
    for i, sign in ((60, 1), (500, -1), (820, 1), (1020, -1)):
        price = 100 + sign * np.arange(60) * 0.6
        price[-4:] -= sign * np.array([0.3, 0.7, 1.5, 2.5])
        frame.iloc[i : i + 60, :4] = np.column_stack(
            (price - 0.1, price + 0.35, price - 0.35, price)
        )
    return frame


def lag(x, n=1):
    return np.r_[np.full(min(n, len(x)), np.nan), x[: max(len(x) - n, 0)]]


def window(x, n, operation=np.mean):
    if n > len(x):
        return np.full(len(x), np.nan)
    block = np.lib.stride_tricks.sliding_window_view(x, n)
    return np.r_[np.full(n - 1, np.nan), operation(block, axis=1)]


def extreme(x, n, upper=True):
    reducer = np.fmax if upper else np.fmin
    return reducer.reduce(
        np.lib.stride_tricks.sliding_window_view(np.r_[np.full(n - 1, np.nan), x], n), axis=1
    )


def ema(x, n):
    result = np.full(len(x), np.nan)
    first = np.flatnonzero(np.isfinite(x))[0] + n - 1
    if first < len(x):
        result[first] = sum(x[first + 1 - n : first + 1]) / n
        for i in range(first + 1, len(x)):
            result[i] = ((n - 1) * result[i - 1] + 2 * x[i]) / (n + 1)
    return result


def up(x):
    delta = np.round(x, 9)
    return (delta > 0) & (lag(delta) <= 0)


@np.errstate(divide="ignore", invalid="ignore")
def reference(bars, name, alternate=False):
    case = CASES[name]
    values = {**case["defaults"], **(case["alternate"] if alternate else {})}
    p = values.get
    o, h, low_price_value, c, v = (
        bars[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")
    )
    n = p("length")
    if name == "directional_volume_average":
        cols = window(v * (c > o), n), window(v * (c < o), n)
    elif name == "moving_average_ratio_extremes":
        a = 4 * c / window(o + h + low_price_value + c, n)
        b, d = extreme(a, p("lookback")), extreme(a, p("lookback"), False)
        weights = (6 * np.arange(n) - 2 * n + 4) / (n * (n + 1))
        cols = a, b, d, (b + d) / 2, window(a, n, lambda block, axis: block @ weights)
    elif name == "moving_average_contrarian_indicator":
        x = c - window(c, n)
        low = extreme(x, n, False)
        a = 100 * (x - low) / (extreme(x, n) - low)
        cols = a, window(a, n)
    elif name == "high_liquidity_threshold":
        a = window(v, n) * p("threshold") / 100
        cols = a, window(a, n), v > a
    elif name == "rollover_lte":
        a, b = lag(c, p("length1")), lag(c, p("length2"))
        d, e = window(c, p("length1")), window(c, p("length2"))
        cols = a, b, d, e, 2 * c - a - b, np.max([a, b, d, e], axis=0), np.min([a, b, d, e], axis=0)
    elif name == "averager":
        a, b = extreme(low_price_value, p("period"), False), extreme(h, p("period"))
        x, y = window(c, p("fast")), window(c, p("slow"))
        cols = [a, b] + list(np.linspace(a, b, 7)[1:-1]) + [x > y, x < y]
    elif name == "value_traded_per_day":
        a = v * np.mean([o, h, low_price_value, c], axis=0)
        cols = a, window(a, n)
    elif name == "k_volatility_bands":
        a = (extreme(h, n) + extreme(low_price_value, n, False)) / 2
        w = p("multiplier") * extreme(window(c, n, np.std), n)
        cols = a, a + w, a - w
    elif name in ("grid_trading_delta", "distance_bands_oscillator"):
        tr = np.max([h - low_price_value, abs(h - lag(c)), abs(low_price_value - lag(c))], axis=0)
        if name == "grid_trading_delta":
            cols = [lag(c) * np.maximum(window(tr / lag(c), n) / 2, p("taker_fees") / 50)]
        else:
            k, b = p("keltner_length"), p("band_length")
            x = ema(c, k) - window(c, b)
            y = p("keltner_multiplier") * ema(tr, k) - p("band_deviation") * window(c, b, np.std)
            cols = (x + y) / c, (x - y) / c, x / c
    elif name == "stochastic_trading_signals":
        a = extreme(low_price_value, p("period_k"), False)
        k = window(100 * (c - a) / (extreme(h, p("period_k")) - a), p("smooth_k"))
        d = window(k, p("smooth_d"))
        cols = k, d, up(k - d) & (np.maximum(k, d) < 20), up(d - k) & (np.minimum(k, d) > 80)
    elif name == "wick_size":
        x = h - np.maximum(o, c) + np.minimum(o, c) - low_price_value
        cols = x, window(x, n) * p("multiplier")
    elif name in ("double_roc", "roc_alert", "roc_screener"):
        x = 100 * (c / lag(c, p("inner_length", n)) - 1)
        if name == "double_roc":
            cols = x, x - lag(x, p("outer_length"))
        elif name == "roc_screener":
            cols = x, x >= p("threshold") + p("extra_points")
        else:
            y, z = up(x - p("threshold")), up(-x - p("threshold"))
            cols = x, y, z, y | z
    elif name == "closing_range":
        a = np.where((h < lag(low_price_value)) & p("close_gaps"), lag(low_price_value), h)
        b = np.where((low_price_value > lag(h)) & p("close_gaps"), lag(h), low_price_value)
        x = ((c - b) / (a - b) - p("threshold")) * (v if p("apply_volume") else 1)
        cols = x, window(x, n)
    elif name == "variation_oscillator":
        x = 100 * window(c, n, np.std) / window(c, n)
        cols = x, x - window(x, p("basis_length"))
    elif name in ("bollinger_band_crossings", "aegis_quantum_volatility_band"):
        a, dev = window(c, n), window(c, n, np.std)
        w = p("inner", p("multiplier")) * dev
        if name == "bollinger_band_crossings":
            cols = a, a + w, a - w, up(c - a - w) | up(c - a + w), up(a + w - c) | up(a - w - c)
        else:
            width = 2 * w / a
            cols = (
                a,
                a + w,
                a - w,
                a + p("outer") * dev,
                a - p("outer") * dev,
                width < p("squeeze_ratio") * window(width, p("squeeze_length")),
                up(c - a - w),
                up(a - w - c),
            )
    elif name == "hg_standard_deviation":
        x = window(c, n, np.std)
        cols = x, extreme(x, p("lookback"))
    elif name == "trailing_average_dollar_volume":
        cols = [window(c * v, n)]
    elif name == "volume_deviation_zones":
        a = window(v, n)
        b = a + p("multiplier") * window(v, n, np.std)
        cols = a, b, v < a, (v > a) & (v < b), v > b
    elif name == "buy_sell_volume_period":
        x = np.where(h == low_price_value, 0, v * (c - low_price_value) / (h - low_price_value))
        y = np.where(h == low_price_value, 0, v - x)
        cols = x, y, window(x, n, np.sum), window(y, n, np.sum)
    elif name == "rolling_range_midpoint":
        a, b = extreme(h, n), extreme(low_price_value, n, False)
        cols = a, b, (a + b) / 2
    elif name == "statistical_reliability_index":
        x = c / lag(c) - 1
        q = window(
            x,
            n,
            lambda block, axis: np.percentile(block, p("percentile"), axis=axis, method="hazen"),
        )
        cv = window(x, n, np.std) / window(x, n)
        a = (
            p("variation_weight") * (cv / p("variation_scale") - 1)
            - p("bias_weight") * c / window(c, n) / p("bias_scale")
            - p("return_weight") * q
        )
        b = window(a, p("stability_length"), np.std)
        cols = a, b, b > p("chop_threshold")
    elif name == "heartbeat_momentum":
        a, b = window(c, p("short_window")), window(c, p("long_window"))
        w = p("threshold") * window(a - b, p("long_window"), np.std)
        cols = a, b, a - b, (a - b) > w, (b - a) > w
    elif name == "urika_trend_strength":
        z = (c - window(c, n)) / (window(c, n, np.std) * p("multiplier"))
        a, b = abs(z - 1), abs(z + 1)
        cols = abs(z), a, b, up(b - a), up(a - b)
    elif name == "volume_breakout_signals":
        x = (v / lag(v) >= 1.5) & (v > window(v, p("volume_length")))
        cols = x & (c > window(c, n)), x & (c < window(c, n))
    elif name == "vffv":
        x, y = h - low_price_value, extreme(h, n) - extreme(low_price_value, n, False)
        cols = 100 * x / v, v / (1000 * y), v / (10000 * x), (v / x) ** 2 / 1e6
    elif name == "volatility_measure":
        a = 100 * (h - low_price_value) / c
        cols = a, window(a, n)
    elif name == "logistic_equation":
        a, b = c - lag(c, n), extreme(h, n) - extreme(low_price_value, n, False)
        cols = a + a * a / b, a - a * a / b, b / 2, -b / 2
    else:
        raise KeyError(name)
    return pd.DataFrame(dict(zip(case["outputs"], cols, strict=True)), index=bars.index)
