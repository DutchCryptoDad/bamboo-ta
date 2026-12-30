"""Drawdowns on a positive ordered equity curve, including its initial balance."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import integer, probability, ratio, series
from .risk import expected_shortfall


def _equity(equity: pd.Series) -> pd.Series:
    x = series(equity)
    if (x <= 0).any():
        raise ValueError("Provide positive equity")
    return x


def _depth(equity: pd.Series) -> pd.Series:
    x = _equity(equity)
    return 1 - x / x.cummax()


def underwater_duration(equity: pd.Series) -> pd.Series:
    """Count consecutive bars strictly below the running high. A tied high resets to zero."""
    below = _depth(equity) > 0
    return below.groupby((~below).cumsum()).cumsum().astype(int).rename("underwater_duration")


def drawdown_episodes(equity: pd.Series) -> pd.DataFrame:
    """Summarize each high-water episode by zero-based positions and positive fractional depth.

    peak is the last tied high, trough the first deepest point, recovery the first regained
    high or NaN. Reports use the entire sample and must not be used at the peak timestamp.
    """
    depth = _depth(equity).to_numpy()
    rows = []
    start = 0
    for i in range(1, len(depth) + 1):
        if i < len(depth) and depth[i] > 0:
            continue
        if i - start > 1:
            trough = start + int(depth[start:i].argmax())
            rows.append((start, trough, i if i < len(depth) else np.nan, depth[trough]))
        start = i
    return pd.DataFrame(rows, columns=["peak", "trough", "recovery", "depth"])


def time_to_recovery(equity: pd.Series) -> pd.Series:
    """Retrospective bars from each episode trough to recovery. Unfinished episodes return NaN."""
    events = drawdown_episodes(equity)
    return (events.recovery - events.trough).astype(float).rename("time_to_recovery")


def conditional_drawdown_at_risk(equity: pd.Series, confidence: float = 0.95) -> float:
    """Average largest pointwise relative depths in the worst 1-confidence fraction of bars."""
    return expected_shortfall(-_depth(equity), probability(confidence))


def pain_index(equity: pd.Series) -> float:
    """Time-average relative depth, including zero at highs and giving each bar equal weight."""
    return float(_depth(equity).mean())


def recovery_factor(equity: pd.Series) -> float:
    """Net monetary change divided by maximum monetary drawdown, NaN without losses."""
    x = _equity(equity)
    return ratio(x.iloc[-1] - x.iloc[0], (x.cummax() - x).max())


def drawdown_frequency(equity: pd.Series) -> float:
    """Number of distinct drawdown starts, including an open episode, per equity transition."""
    return ratio(len(drawdown_episodes(equity)), len(equity) - 1)


def rolling_max_drawdown(equity: pd.Series, length: int = 20) -> pd.Series:
    """Maximum positive peak-to-later-trough decline entirely inside each full trailing window."""
    return (
        _equity(equity)
        .rolling(integer(length))
        .apply(lambda x: (1 - x / np.maximum.accumulate(x)).max(), raw=True)
        .rename("rolling_max_drawdown")
    )


def drawup(equity: pd.Series) -> pd.Series:
    """Current fractional gain over the running minimum including the current observation."""
    x = _equity(equity)
    return (x / x.cummin() - 1).rename("drawup")


def drawdown_area(equity: pd.Series) -> float:
    """Sum relative depths using a rectangular area of one unit of time per observation."""
    return float(_depth(equity).sum())


def average_drawdown_depth(equity: pd.Series) -> float:
    """Mean of the deepest relative losses per episode, including open episodes. Zero with none."""
    episodes = drawdown_episodes(equity)
    return float(episodes.depth.mean()) if len(episodes) else 0.0


def longest_loss_streak(returns: pd.Series) -> int:
    """Maximum count of consecutive strictly negative returns, reset by zeros or gains."""
    negative = series(returns) < 0
    return int(negative.groupby((~negative).cumsum()).cumsum().max())
