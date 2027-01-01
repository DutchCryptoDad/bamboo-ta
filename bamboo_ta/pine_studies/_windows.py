"""Shared trailing operations for closed-bar studies."""

import numpy as np
import pandas as pd

from bamboo_ta._pine_series import highest, lowest, slope
from bamboo_ta._pine_stats import ratio


def lag(x, n=1):
    return x.shift(n)


def prior(x, n=1):
    return x.shift(n, fill_value=False)


def rounded(x, n):
    return np.floor(x * 10**n + 0.5) / 10**n


def full_high(x, n):
    return x.rolling(n).max()


def full_low(x, n):
    return x.rolling(n).min()


def ema(x, n):
    return x.ewm(span=n, adjust=False, ignore_na=True).mean()


def linear(x, n):
    if n == 1:
        return x
    return x.rolling(n).mean() + (n - 1) * slope(x, n) / 2


def stoch(x, h, low_price_value, n):
    bottom = lowest(low_price_value, n)
    return 100 * ratio(x - bottom, highest(h, n) - bottom)


def runs(event):
    positions = np.arange(len(event))
    last = np.maximum.accumulate(np.where(event, -1, positions))
    return pd.Series(positions - last, index=event.index)


def top_level(x, n):
    from bamboo_ta._pine_series import pivot

    return pivot(x, n, n).ffill()


def at_event(x, event):
    return x.where(event).ffill()


def initial_sum(x):
    return x.where(np.arange(len(x)) > 0, 0.0).cumsum()


def regime(bull, bear):
    return (
        pd.Series(np.select([bull, bear], [1, -1], default=np.nan), index=bull.index)
        .ffill()
        .fillna(0)
    )


def scaled_move(x, n):
    bottom = lowest(x, n)
    span = highest(x, n) - bottom
    return ratio(x - bottom, span).mask(span == 0, 0)


def strict_rsi(x, n):
    from bamboo_ta._wilder import seeded_rma

    change = x.diff()
    gains = seeded_rma(change.clip(lower=0), n)
    losses = seeded_rma(-change.clip(upper=0), n)
    return ratio(100 * gains, gains + losses).mask(losses == 0, 100)


def oscillator_range(x, n):
    # Rounded ties reflect Pine comparison precision, so flat runs cannot invent extremes.
    low = lowest(x, n)
    width = highest(x, n) - low
    return ratio(100 * (x - low), width).where(width.round(9) > 0)


def valid(x):
    return x.notna()


def is_pivot(x, n):
    from bamboo_ta._pine_series import pivot

    return pivot(x, n, n).notna()


def full_stoch(x, h, low_price_value, n):
    bottom = full_low(low_price_value, n)
    width = full_high(h, n) - bottom
    result = ratio(100 * (x - bottom), width)
    return result.mask(width == 0, result.ffill())
