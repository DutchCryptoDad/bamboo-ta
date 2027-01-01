"""Trailing chart primitives with positional updates and no global state."""

import numpy as np
import pandas as pd

from ._pine_series import pivot
from ._rolling import _rolling_reduce


def choose(condition, yes, no):
    return pd.Series(np.where(condition, yes, no), index=condition.index)


def first(event):
    return event & ~event.shift(1, fill_value=False)


def last_high(values, left, right):
    return pivot(values, left, right).ffill()


def trough(values, depth):
    return pivot(-values, depth, depth).notna()


def turn(values, stride):
    rising = values > values.shift(stride)
    falling = values < values.shift(stride)
    return (
        rising.shift(3 * stride, fill_value=False)
        & rising.shift(2 * stride, fill_value=False)
        & falling.shift(stride, fill_value=False)
        & falling
    )


def occurrence(event, values, steps):
    indices = np.flatnonzero(event)
    result = np.full(len(values), np.nan)
    if len(indices) > steps:
        result[indices[steps:]] = values.to_numpy()[indices[: len(indices) - steps]]
    return pd.Series(result, index=values.index).ffill()


def raw_span(high, low, close):
    prior = close.shift()
    return np.maximum(high, prior) - np.minimum(low, prior)


def true_span(high, low, close):
    return raw_span(high, low, close).fillna(high - low)


def middle(values, length):
    return values.rolling(length).quantile(0.5, interpolation="lower")


def absolute_dev(values, length):
    def reduce(block):
        return np.mean(np.abs(block - block.mean(axis=1, keepdims=True)), axis=1)

    return _rolling_reduce(values, length, reduce)


def ha_start(open_, close, price):
    # The first synthetic open is the first body midpoint.
    previous = price.shift()
    return previous.where(previous.notna(), (open_ + close) / 2).ewm(alpha=0.5, adjust=False).mean()


def ha_stop(close, peak, floor):
    stop = np.nan
    result = []
    for price, high, low in zip(close, peak.shift(), floor.shift()):
        stop = high if price < stop else low if price > stop else 0.0
        result.append(stop)
    return pd.Series(result, index=close.index)


def ratchet(close, boundary):
    prior = np.nan
    values = []
    for price, level in zip(close.shift(), boundary):
        prior = max(level, prior) if price > prior else level
        values.append(prior)
    return pd.Series(values, index=close.index)


def trend_side(close, support, resistance):
    return (
        choose(close > resistance.shift(), 1, choose(close < support.shift(), -1, np.nan))
        .ffill()
        .fillna(1)
    )


def laguerre_start(price):
    values = price.to_numpy(dtype=float)
    return (
        pd.Series(np.r_[0.0, values])
        .ewm(alpha=0.8, adjust=False)
        .mean()
        .iloc[1:]
        .set_axis(price.index)
    )


def laguerre_step(source, feedback):
    previous = 0.0
    values = []
    for value, prior in zip(source, source.shift(fill_value=0.0)):
        previous = prior + feedback * (previous - value)
        values.append(previous)
    return pd.Series(values, index=source.index)


def variable_mean(price, period):
    last = np.nan
    values = []
    for x, n in zip(price, period):
        last = x if np.isnan(last) else last + 2 * (x - last) / (n + 1)
        values.append(last)
    return pd.Series(values, index=price.index)


def two_pole(price):
    angle = 1.414 * np.pi / 3
    decay = np.exp(-angle)
    b = 2 * decay * np.cos(angle)
    c = -(decay**2)
    values = price.to_numpy(copy=True)
    midpoints = (price + price.shift()) / 2
    for i in range(2, len(values)):
        if np.isfinite(values[i - 2 : i]).all():
            values[i] = (1 - b - c) * midpoints.iat[i] + b * values[i - 1] + c * values[i - 2]
    return pd.Series(values, index=price.index)


def stable_position(values, length):
    """Treat sub-nanounit spreads in dimensionless scores as flat."""
    window = values.rolling(length, min_periods=1)
    floor = window.min()
    spread = window.max() - floor
    return (values - floor) / spread.where(spread > 1e-9)


def maximum_period(length):
    return max(8, length)


def pooled_spread(high, low, period):
    """Population standard deviation of both endpoints in each window."""
    endpoints = np.column_stack([high, low]).ravel()
    result = np.full(len(high), np.nan)
    if len(high) >= period:
        blocks = np.lib.stride_tricks.sliding_window_view(endpoints, 2 * period)[::2]
        for start in range(0, len(blocks), 256):
            sample = blocks[start : start + 256]
            result[period - 1 + start : period - 1 + start + len(sample)] = sample.std(axis=1)
    return pd.Series(result, index=high.index)


def tail_score(z):
    """The chart uses a fourth-power normal approximation with a finite upper limit."""

    def residual(x):
        return (1 + x * (0.278393 + x * (0.230389 + x * (0.000972 + 0.078108 * x)))) ** -4

    return 50 * (residual(z) + residual(100 / np.sqrt(2)))


def full_high(values, length):
    return values.rolling(length).max()


def full_low(values, length):
    return values.rolling(length).min()


def midpoint_quantile(values, length, probability):
    if length == 1:
        return values.copy()
    position = max(0, min(length - 1, probability * length - 0.5))
    return values.rolling(length).quantile(position / (length - 1))


def ended(event):
    return ~event & event.shift(fill_value=False)
