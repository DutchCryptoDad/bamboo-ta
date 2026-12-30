"""Retrospective trade outcomes. Supply closed trades or one complete path at a time."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, positive, ratio, scalar, series
from .costs import queue_wait_time


def trade_expectancy(pnl: pd.Series) -> float:
    """Mean net P&L per closed trade including breakeven trades, in supplied units."""
    return float(series(pnl).mean())


def profit_factor(pnl: pd.Series) -> float:
    """Sum winners divided by absolute gross loss. Undefined without losing trades."""
    x = series(pnl)
    return ratio(x.clip(lower=0).sum(), -x.clip(upper=0).sum())


def payoff_ratio(pnl: pd.Series) -> float:
    """Mean winner divided by absolute mean loser. Excludes flat trades. NaN if either side is absent."""
    x = series(pnl)
    return ratio(x[x > 0].mean(), -x[x < 0].mean())


def trade_win_rate(pnl: pd.Series) -> float:
    """Fraction strictly profitable among all supplied closed trades, including flat trades."""
    return float(series(pnl).gt(0).mean())


def _path(prices: pd.Series, entry: float, side: int) -> pd.Series:
    if scalar(side) not in [-1, 1]:
        raise ValueError("side must be +/-1")
    return side * (series(prices) / positive(entry) - 1)


def maximum_adverse_excursion(prices: pd.Series, entry: float, side: int = 1) -> float:
    """Worst unfavorable move as nonnegative fraction of entry. Use lows for longs, highs for shorts."""
    return max(0.0, float(-_path(prices, entry, side).min()))


def maximum_favorable_excursion(prices: pd.Series, entry: float, side: int = 1) -> float:
    """Largest favorable fraction of entry. Use highs for longs (+1), lows for shorts (-1)."""
    return max(0.0, float(_path(prices, entry, side).max()))


def trade_capture_ratio(prices: pd.Series, entry: float, side: int = 1) -> float:
    """Final signed return over maximum favorable return on a path ending with the exit fill."""
    path = _path(prices, entry, side)
    return ratio(path.iloc[-1], max(0.0, path.max()))


def trade_duration_summary(opened: pd.DatetimeIndex, closed: pd.DatetimeIndex) -> pd.Series:
    """Min, median, mean and max elapsed seconds for positionally paired entry and exit times."""
    seconds = queue_wait_time(opened, closed)
    return seconds.agg(["min", "median", "mean", "max"]).rename("seconds")


def r_multiple_distribution(pnl: pd.Series, risk: pd.Series) -> pd.Series:
    """Per-trade net outcome in multiples of positive initial cash risk, preserving trade order."""
    aligned(pnl, risk)
    r = series(risk)
    if (r <= 0).any():
        raise ValueError("Risk must be positive")
    return (series(pnl) / r).rename("r_multiple")


def consecutive_trade_runs(pnl: pd.Series) -> pd.Series:
    """Signed streak length per trade. Winners positive, losses negative and flat trades reset to zero."""
    sign = np.sign(series(pnl)).astype(int)
    return ((sign.groupby(sign.ne(sign.shift()).cumsum()).cumcount() + 1) * sign).rename(
        "consecutive_trade_runs"
    )


def exposure_time(positions: pd.Series) -> float:
    """Fraction of equally spaced periods with nonzero position, counting shorts as exposure."""
    return float(series(positions).ne(0).mean())


def trade_cost_attribution(
    gross: pd.Series, fees: pd.Series, slippage: pd.Series, funding: pd.Series
) -> pd.DataFrame:
    """Decompose aligned trade P&L into gross, signed costs and net. Costs paid are positive."""
    aligned(gross, fees, slippage, funding)
    x = pd.DataFrame(
        {
            "gross": series(gross),
            "fees": series(fees),
            "slippage": series(slippage),
            "funding": series(funding),
        }
    )
    x["net"] = x.gross - x.fees - x.slippage - x.funding
    return x
