"""Full-sample risk measures on simple, fractional period returns.

A positive VaR is a loss. Ratios with zero denominators are undefined (NaN).
All observations must be finite. These retrospective tools are not entry signals.
"""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd

from ._common import integer, probability, ratio, scalar, series


def historical_var(returns: pd.Series, confidence: float = 0.95) -> float:
    """Return the linear empirical confidence quantile of losses, minus simple returns."""
    return float((-series(returns)).quantile(probability(confidence)))


def expected_shortfall(returns: pd.Series, confidence: float = 0.95) -> float:
    """Average losses in the worst (1-confidence) mass with fractional boundary weight."""
    losses = np.sort(-series(returns).to_numpy())[::-1]
    mass = (1 - probability(confidence)) * len(losses)
    # Integrate the empirical quantile so tied losses do not expand the tail.
    return float(losses @ np.clip(mass - np.arange(len(losses)), 0, 1) / mass)


def parametric_var(returns: pd.Series, confidence: float = 0.95) -> float:
    """Estimate one-period Gaussian loss quantile using sample standard deviation."""
    r = series(returns, 2)
    return float(NormalDist().inv_cdf(probability(confidence)) * r.std() - r.mean())


def cornish_fisher_var(returns: pd.Series, confidence: float = 0.95) -> float:
    """Cornish–Fisher loss quantile with unbiased skew, excess kurtosis and squared skew correction.

    Requires four returns. The approximation can be non-monotone in heavy tails.
    """
    loss = -series(returns, 4)
    z = NormalDist().inv_cdf(probability(confidence))
    s, k = loss.skew(), loss.kurt()
    adjusted = z + (z * z - 1) * s / 6 + (z**3 - 3 * z) * k / 24 - (2 * z**3 - 5 * z) * s * s / 36
    return float(loss.mean() + loss.std() * adjusted)


def lower_partial_moment(returns: pd.Series, target: float = 0.0, order: int = 2) -> float:
    """Mean positive target shortfall raised to order, including zeros for all other periods."""
    return float((scalar(target) - series(returns)).clip(lower=0).pow(integer(order)).mean())


def omega_ratio(returns: pd.Series, target: float = 0.0) -> float:
    """Sum excess above the per-period target divided by summed shortfall below it."""
    x = series(returns) - scalar(target)
    return ratio(x.clip(lower=0).sum(), -x.clip(upper=0).sum())


def _path(returns: pd.Series, periods: int) -> tuple[float, np.ndarray]:
    r = series(returns).to_numpy()
    if np.min(r) < -1:
        raise ValueError("Compounding requires returns >= -1")
    equity = np.r_[1.0, np.cumprod(1 + r)]
    return float(equity[-1] ** (integer(periods) / len(r)) - 1), 1 - equity[
        1:
    ] / np.maximum.accumulate(equity)[1:]


def calmar_ratio(returns: pd.Series, periods: int = 252) -> float:
    """CAGR divided by maximum relative drawdown including initial equity of one.

    Set periods to observations per year, e.g. 365 for daily crypto data.
    """
    growth, losses = _path(returns, periods)
    return ratio(growth, losses.max())


def gain_to_pain_ratio(returns: pd.Series) -> float:
    """Net arithmetic return sum divided by absolute gross loss, using the supplied frequency."""
    r = series(returns)
    return ratio(r.sum(), -r.clip(upper=0).sum())


def tail_ratio(returns: pd.Series, confidence: float = 0.95) -> float:
    """Absolute upper divided by absolute lower symmetric empirical quantile. Use confidence > 0.5."""
    r = series(returns)
    if probability(confidence) <= 0.5:
        raise ValueError("Use an upper-tail quantile")
    return ratio(abs(r.quantile(confidence)), abs(r.quantile(1 - confidence)))


def kappa_three(returns: pd.Series, target: float = 0.0) -> float:
    """Mean excess over per-period target divided by the cube root of third lower partial moment."""
    return ratio(
        series(returns).mean() - scalar(target), np.cbrt(lower_partial_moment(returns, target, 3))
    )


def martin_ratio(returns: pd.Series, periods: int = 252, annual_target: float = 0.0) -> float:
    """Annualized geometric excess over annual_target per unit RMS drawdown (Ulcer Index).

    periods denotes observations per year. Both excess and drawdowns use fractional units.
    """
    growth, losses = _path(returns, periods)
    return ratio(growth - scalar(annual_target), np.sqrt(np.mean(losses**2)))


def pain_ratio(returns: pd.Series, periods: int = 252, annual_target: float = 0.0) -> float:
    """CAGR minus annual target per unit mean drawdown. periods is observations per year."""
    growth, losses = _path(returns, periods)
    return ratio(growth - scalar(annual_target), losses.mean())
