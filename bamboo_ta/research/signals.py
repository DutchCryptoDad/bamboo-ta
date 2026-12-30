"""Causal signal transformations. Binary inputs are observed events, including level repeats."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, event, frame, integer, scalar, series


def bars_since_event(condition: pd.Series) -> pd.Series:
    """Zero on true bars, elapsed rows since last true otherwise. NaN before first event."""
    hit = event(condition)
    positions = np.arange(len(hit))
    return (positions - pd.Series(positions, index=hit.index).where(hit).ffill()).rename(
        "bars_since_event"
    )


def value_when_event(condition: pd.Series, values: pd.Series, occurrence: int = 0) -> pd.Series:
    """Value at occurrence-th most recent true bar (zero means latest). Missing values stay missing."""
    aligned(condition, values)
    hit = event(condition)
    positions = np.flatnonzero(hit)
    ordinal = hit.cumsum().to_numpy() - 1 - integer(occurrence, 0)
    out = np.full(len(hit), np.nan)
    valid = ordinal >= 0
    out[valid] = values.to_numpy(dtype=float, na_value=np.nan)[positions[ordinal[valid]]]
    return pd.Series(out, index=hit.index, name="value_when_event")


def event_debounce(condition: pd.Series, quiet_bars: int = 1) -> pd.Series:
    """Accept an event only after quiet_bars rows without raw events. Accept the first event."""
    hits = event(condition)
    seen = hits.shift(1, fill_value=False).rolling(integer(quiet_bars), min_periods=1).max()
    return (hits & seen.eq(0)).rename("event_debounce")


def signal_cooldown(condition: pd.Series, bars: int = 1) -> pd.Series:
    """Suppress the next bars rows after each accepted event. Ignored hits do not restart the timer."""
    hits = event(condition)
    free = 0
    wait = integer(bars, 0)
    out = np.zeros(len(hits), dtype=bool)
    for i in np.flatnonzero(hits):
        if i >= free:
            out[i] = True
            free = int(i) + wait + 1
    return pd.Series(out, index=hits.index, name="signal_cooldown")


def hysteresis_state(
    values: pd.Series, low: float, high: float, initial: bool = False
) -> pd.Series:
    """Latch on at or above high, off at or below low, and retain prior state between thresholds."""
    if scalar(low) >= scalar(high) or not isinstance(initial, bool):
        raise ValueError("Require low < high and a binary initial state")
    x = series(values)
    out = np.where(x >= high, 1.0, np.where(x <= low, 0.0, np.nan))
    return (
        pd.Series(out, index=x.index, name="hysteresis_state")
        .ffill()
        .fillna(int(initial))
        .astype(bool)
    )


def signal_persistence(condition: pd.Series, bars: int = 2) -> pd.Series:
    """True after at least bars consecutive true observations, including the current row."""
    return event(condition).rolling(integer(bars)).sum().eq(bars).rename("signal_persistence")


def signal_expiry(condition: pd.Series, lifetime: int = 3) -> pd.Series:
    """Keep events active for lifetime bars including the trigger. Repeated hits refresh expiry."""
    return bars_since_event(condition).lt(integer(lifetime)).rename("signal_expiry")


def _directions(signals: pd.Series) -> pd.Series:
    x = series(signals)
    if not x.isin([-1, 0, 1]).all():
        raise ValueError("Only -1, 0, +1 signals are supported")
    return x.astype(int)


def alternating_events(signals: pd.Series) -> pd.Series:
    """Keep the first nonzero direction and subsequent reversals. Zero means no event."""
    x = _directions(signals)
    prior = x.where(x != 0).ffill().shift()
    return x.where(x != prior, 0).rename("alternating_events")


def sequence_within_bars(first: pd.Series, second: pd.Series, bars: int = 3) -> pd.Series:
    """Flag second when a first occurred strictly earlier among the preceding bars rows."""
    aligned(first, second)
    return (event(second) & signal_expiry(first, bars).shift(1, fill_value=False)).rename(
        "sequence_within_bars"
    )


def event_confluence(data: pd.DataFrame, minimum: int = 2) -> pd.Series:
    """Require minimum simultaneous true votes across distinct binary columns."""
    x = frame(data)
    if not x.isin([0, 1]).all().all() or integer(minimum) > x.shape[1]:
        raise ValueError("Check binary votes and minimum")
    return (x.sum(axis=1) >= minimum).rename("event_confluence")


def resolve_signal_conflicts(buy: pd.Series, sell: pd.Series, tie: int = 0) -> pd.Series:
    """Encode buy as +1, sell as -1, no event as zero. Simultaneous events use tie (-1,0,+1)."""
    aligned(buy, sell)
    if scalar(tie) not in (-1, 0, 1):
        raise ValueError("Invalid tie rule")
    a, b = event(buy), event(sell)
    return (a.astype(int) - b.astype(int)).mask(a & b, int(tie)).rename("resolve_signal_conflicts")


def signal_to_position(signals: pd.Series, exit_event: pd.Series, delay: int = 1) -> pd.Series:
    """Latch signed entries until exit or reversal, then delay execution. Exit wins a tie."""
    aligned(signals, exit_event)
    x = _directions(signals)
    state = x.where(x != 0).mask(event(exit_event), 0).ffill().fillna(0)
    return state.shift(integer(delay, 0), fill_value=0).astype(int).rename("signal_to_position")
