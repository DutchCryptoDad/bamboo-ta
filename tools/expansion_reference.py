"""Scalar, dense OHLCV oracle independent of Bamboo TA and the Pine engines."""

from math import nan
from statistics import fmean, pstdev

import numpy as np
import pandas as pd

from tools.validation_pilot import fixture


def market():
    bars = fixture(n=320)
    t = np.arange(len(bars))
    bars.open += 0.7 * np.sin(t)
    bars.high += np.where(t % 23 == 0, 16, 0)
    bars.low -= np.where(t % 19 == 0, 13, 0)
    return bars


# Source order and two fully specified study configurations.
CASES = {
    "atr_percentile_rank": (
        ["atr_rank", "atr_rank_ema", "atr_rank_low", "atr_rank_high"],
        dict(atr_length=10, lookback=50, ema_length=20, extreme=10),
        dict(atr_length=5, lookback=17, ema_length=7, extreme=20),
    ),
    "chandelier_exit": (
        ["ce_long", "ce_short"],
        dict(period=22, mult=3.0),
        dict(period=7, mult=1.5),
    ),
    "cumulative_volume_delta": (
        ["cvd_buy", "cvd_sell", "cvd_strength", "cvd"],
        dict(length=14),
        dict(length=5),
    ),
    "bollinger_bands_percent_b": (
        ["bb_percent_b", "bb_width"],
        dict(length=20, mult=2.0),
        dict(length=8, mult=1.25),
    ),
    "schwager_volatility_ratio": (
        ["schwager_ratio", "buy_signal", "sell_signal"],
        dict(period=13, threshold=0.6),
        dict(period=7, threshold=0.4),
    ),
}


def ema(values, n):
    state = None
    for value in values:
        state = value if state is None else ((n - 1) * state + 2 * value) / (n + 1)
        yield state


def reference(bars, name, alternate=False):
    labels, default, other = CASES[name]
    config = other if alternate else default
    n, *settings = config.values()
    o, h, low_price_value, c, v = (
        bars[key].tolist() for key in ("open", "high", "low", "close", "volume")
    )
    tr = [
        max(hi - lo, abs(hi - prev), abs(lo - prev))
        for hi, lo, prev in zip(h, low_price_value, [c[0]] + c[:-1])
    ]
    rows = []
    if name in ("chandelier_exit", "atr_percentile_rank"):
        atr = [nan] * (n - 1) + [fmean(tr[:n])]
        for value in tr[n:]:
            atr.append(((n - 1) * atr[-1] + value) / n)
        if name == "atr_percentile_rank":
            window, span, edge = settings
            ranks = [
                100 * sum(prior <= atr[i] for prior in atr[i - window : i]) / window
                for i in range(window, len(c))
            ]
            rows = [
                (x, y, x if x < edge else nan, x if x > 100 - edge else nan)
                for x, y in zip(ranks, ema(ranks, span))
            ]
        else:
            rows = [
                (
                    max(h[i - n + 1 : i + 1]) - atr[i] * settings[0],
                    min(low_price_value[i - n + 1 : i + 1]) + atr[i] * settings[0],
                )
                for i in range(n - 1, len(c))
            ]
    elif name == "cumulative_volume_delta":
        buys, sells = [], []
        for start, high, low, end, size in zip(o, h, low_price_value, c, v):
            share = size / (high - low)
            half = (high - max(start, end) + min(start, end) - low) / 2
            buys.append(share * (half + max(0, end - start)))
            sells.append(share * (half + max(0, start - end)))
        buy, sell = list(ema(buys, n)), list(ema(sells, n))
        wave = ema(map(max, buy, sell), n)
        rows = [(a, b, w, a - b) for a, b, w in zip(buy, sell, wave)]
    elif name == "bollinger_bands_percent_b":
        for end in range(n, len(c) + 1):
            values = c[end - n : end]
            mid = fmean(values)
            radius = pstdev(values) * settings[0]
            rows.append(
                (
                    5 + 5 * (values[-1] - mid) / radius if radius else nan,
                    20 * radius / mid if mid else nan,
                )
            )
    else:
        previous = nan
        level = settings[0]
        for i in range(n, len(c)):
            top = max(h[i - n + 1 : i + 1] + [c[i - n]])
            bottom = min(low_price_value[i - n + 1 : i + 1] + [c[i - n]])
            ratio = tr[i] / (top - bottom) if top > bottom else nan
            recent = c[max(0, i - 4) : i + 1]
            rows.append(
                (
                    ratio,
                    int(previous <= level < ratio and c[i] > min(recent)),
                    int(previous >= level > ratio and c[i] < max(recent)),
                )
            )
            previous = ratio
    frame = pd.DataFrame(rows, columns=labels, index=bars.index[len(c) - len(rows) :]).reindex(
        bars.index
    )
    for label in ("buy_signal", "sell_signal"):
        if label in frame:
            frame[label] = frame[label].fillna(0).astype(int)
    return frame
