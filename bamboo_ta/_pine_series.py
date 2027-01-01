"""Trailing chart calculations. All state is local to one invocation."""

import numpy as np
import pandas as pd

from ._pine_stats import deviation, ema, ratio, weighted
from ._wilder import seeded_rma
from .utils import safe_round


def mean(x: pd.Series, length: int) -> pd.Series:
    return x.rolling(length).mean()


def highest(x: pd.Series, length: int) -> pd.Series:
    return x.rolling(length, min_periods=1).max()


def lowest(x: pd.Series, length: int) -> pd.Series:
    return x.rolling(length, min_periods=1).min()


def location(x, high, low, length):
    floor = lowest(low, length)
    return ratio(x - floor, highest(high, length) - floor)


def standard(x, length):
    return ratio(x - mean(x, length), deviation(x, length))


def blend(total, numerator):
    if total == 0:
        raise ValueError("Weights must have nonzero sum")
    return numerator / total


def roc(x, lag):
    return 100 * ratio(x.diff(lag), x.shift(lag))


def average(x, length, mode):
    methods = {"ema": ema, "sma": mean, "rma": seeded_rma, "wma": weighted}
    if mode not in methods:
        raise ValueError("Expected ema, sma, rma or wma")
    return methods[mode](x, length)


def select_source(close, volume, mode):
    if mode == "product":
        return close * volume
    if mode == "volume":
        return volume
    if mode == "price":
        return close
    raise ValueError("Expected price, volume or product")


def cross_up(x):
    rounded = safe_round(x)
    return (rounded > 0) & (rounded.shift() <= 0)


def cross_down(x):
    return cross_up(-x)


def slope(x, length):
    weights = np.arange(length) - (length - 1) / 2
    if len(x) < length:
        return x * np.nan
    values = np.convolve(x.to_numpy(), weights[::-1], mode="valid") / (weights @ weights)
    return pd.Series(np.pad(values, (length - 1, 0), constant_values=np.nan), index=x.index)


def since(event):
    bars = pd.Series(np.arange(len(event)), index=event.index)
    return bars - bars.where(event).ffill()


def state(up, down):
    return (
        pd.Series(np.select([up, down], [2, -2], default=np.nan), index=up.index).ffill().fillna(0)
    )


def pivot(x, left, right):
    """Report only at confirmation. The newest bar wins ties."""
    center = x.shift(right)
    return center.where(
        (center >= x.shift(right + 1).rolling(left).max()) & (center > x.rolling(right).max())
    )


def compare_pivots(x):
    points = x.where(x > 0)
    previous = points.ffill().shift().where(points.notna()).ffill()
    latest = points.ffill()
    return latest, np.sign(latest - previous).fillna(0)


def orders(x, width):
    """Source tests third order on every first-order event, including repeated confirmations."""
    delta = x.diff()
    first = (delta.shift(1) < 0) & (delta.shift(2) > 0)
    if width == 5:
        first = (
            (delta.shift(1) < 0)
            & (delta.shift(2) < 0)
            & (delta.shift(3) > 0)
            & (delta.shift(4) > 0)
        )
    second = np.zeros(len(x), dtype=bool)
    third = second.copy()
    history, promoted = [], []
    for pos in np.flatnonzero(first):
        history.append(x.iat[pos - width // 2 - 1])
        if len(history) >= 3 and history[-3] < history[-2] > history[-1]:
            second[pos] = True
            promoted.append(history[-2])
        third[pos] = len(promoted) >= 3 and promoted[-3] < promoted[-2] > promoted[-1]
    return first, second, third


def follow(high, low, close, unit, up, down, target, failure, max_bars):
    """Resolve the previous position before considering a new event at this close."""
    output = np.zeros((8, len(close)), dtype=int)
    direction = started = successes_up = successes_down = count_up = count_down = 0
    entry = size = 0.0
    for i, (h, low_price_value, c, atr, bull, bear) in enumerate(
        zip(high, low, close, unit, up, down)
    ):
        if direction:
            favorable, adverse = (
                (h - entry, entry - low_price_value)
                if direction > 0
                else (entry - low_price_value, h - entry)
            )
            if adverse >= failure * size:
                output[2, i] = 1
            elif favorable >= target * size:
                output[1, i] = 1
                successes_up += direction > 0
                successes_down += direction < 0
            elif i - started >= max_bars:
                output[3, i] = 1
            if output[1, i] or output[2, i] or output[3, i]:
                direction = 0
        if not direction and (bull or bear) and atr > 0:
            direction = 1 if bull else -1
            count_up += direction > 0
            count_down += direction < 0
            started, entry, size = i, c, atr
        output[0, i] = direction
        output[4:, i] = count_up, count_down, successes_up, successes_down
    return output
