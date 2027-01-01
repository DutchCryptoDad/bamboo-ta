"""Portfolio algebra with explicit asset order. Use contemporaneously available holdings only."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, frame, integer, positive, scalar, series


def _cov(covariance: pd.DataFrame, strict: bool = False) -> np.ndarray:
    x = frame(covariance)
    if not x.index.equals(x.columns):
        raise ValueError("Both covariance axes must identify the same ordered assets")
    a = np.asarray(x.to_numpy())
    if not np.allclose(a, a.T, atol=1e-14, rtol=1e-10):
        raise ValueError("Expected a symmetric matrix")
    if strict:
        try:
            np.linalg.cholesky(a)
        except np.linalg.LinAlgError as e:
            raise ValueError("Require positive definite covariance") from e
    elif np.linalg.eigvalsh(a).min() < -1e-12 * abs(a).max():
        raise ValueError("Require positive semidefinite covariance")
    return a


def _aligned_weights(weights: pd.Series, columns: pd.Index) -> np.ndarray:
    if not weights.index.is_unique or not weights.index.equals(columns):
        raise ValueError("Use identical asset labels and ordering")
    return np.asarray(series(weights).to_numpy())


def rolling_covariance(data: pd.DataFrame, length: int = 20) -> pd.DataFrame:
    """Trailing sample covariance of simultaneous asset returns, indexed by time then asset.

    First length-1 matrices are missing. Data columns are ordered asset identifiers.
    """
    return frame(data).rolling(integer(length, 2)).cov(pairwise=True, ddof=1)


def shrinkage_covariance(data: pd.DataFrame, intensity: float = 0.2) -> pd.DataFrame:
    """Blend sample covariance toward its diagonal by a fixed fraction. Variances stay unchanged."""
    cov = frame(data, 2).cov()
    alpha = scalar(intensity, low=0, high=1)
    return (1 - alpha) * cov + alpha * np.diag(np.diag(cov))


def marginal_risk_contribution(weights: pd.Series, covariance: pd.DataFrame) -> pd.Series:
    """Volatility gradient, covariance times weights divided by portfolio standard deviation.

    Multiply by signed weights to obtain additive component contributions.
    """
    x = _cov(covariance)
    w = _aligned_weights(weights, covariance.index)
    return pd.Series(
        (x @ w) / np.sqrt(positive(w @ x @ w)),
        index=weights.index,
        name="marginal_risk_contribution",
    )


def equal_risk_weights(
    covariance: pd.DataFrame, tolerance: float = 1e-10, max_iter: int = 1000
) -> pd.Series:
    """Long-only equal risk budgets by cyclic coordinate descent, normalized to sum to one.

    Solve w[i] times (covariance @ w)[i] = 1 before normalization. Raise on nonconvergence.
    """
    a = _cov(covariance, strict=True)
    threshold = positive(tolerance)
    w = 1 / np.sqrt(np.diag(a))
    for _ in range(integer(max_iter)):
        for i in range(len(w)):
            b = a[i] @ w - a[i, i] * w[i]
            root = np.hypot(b, 2 * np.sqrt(a[i, i]))
            # Avoid cancellation when the off-diagonal contribution is positive.
            w[i] = 2 / (b + root) if b >= 0 else (root - b) / (2 * a[i, i])
        if np.max(np.abs(w * (a @ w) - 1)) <= threshold:
            return pd.Series(w / w.sum(), index=covariance.index, name="equal_risk_weights")
    raise ValueError("Risk balancing did not converge")


def inverse_volatility_weights(covariance: pd.DataFrame) -> pd.Series:
    """Long-only weights proportional to reciprocal asset volatility, ignoring correlations."""
    var = np.diag(_cov(covariance))
    if (var <= 0).any():
        raise ValueError("Require positive variances")
    w = 1 / np.sqrt(var)
    return pd.Series(w / w.sum(), index=covariance.index, name="inverse_volatility_weights")


def minimum_variance_weights(covariance: pd.DataFrame) -> pd.Series:
    """Fully invested global minimum variance solution. Short positions are permitted."""
    x = _cov(covariance, strict=True)
    w = np.linalg.solve(x, np.ones(len(x)))
    return pd.Series(w / w.sum(), index=covariance.index, name="minimum_variance_weights")


def diversification_ratio(weights: pd.Series, covariance: pd.DataFrame) -> float:
    """Long-only weighted asset volatilities divided by portfolio volatility."""
    x = _cov(covariance)
    w = _aligned_weights(weights, covariance.index)
    if w.min() < 0:
        raise ValueError("Long-only measure")
    return float((w @ np.sqrt(np.diag(x))) / np.sqrt(positive(w @ x @ w)))


def effective_number_of_bets(weights: pd.Series) -> float:
    """Inverse concentration of gross weight shares. Counts positions, not independent risk factors."""
    gross = series(weights).abs()
    shares = gross / positive(gross.sum())
    return float(1 / (shares @ shares))


def portfolio_turnover(weights: pd.Series, previous: pd.Series) -> float:
    """Half L1 weight change for fully invested portfolios. Include cash as an asset when applicable."""
    aligned(weights, previous)
    return float((series(weights) - series(previous)).abs().sum() / 2)


def drifted_weights(weights: pd.Series, returns: pd.Series) -> pd.Series:
    """End-of-period weights after fractional asset returns with any unallocated cash earning zero."""
    aligned(weights, returns)
    w, r = series(weights), series(returns)
    if (r < -1).any():
        raise ValueError("Asset returns cannot fall below -100%")
    return (w * (1 + r) / positive(1 + w @ r)).rename("drifted_weights")


def portfolio_factor_exposure(weights: pd.Series, loadings: pd.DataFrame) -> pd.Series:
    """Weight each asset's factor loadings and sum by factor. Rows are assets, columns are factors."""
    w = _aligned_weights(weights, loadings.index)
    return pd.Series(
        w @ frame(loadings).to_numpy(), index=loadings.columns, name="portfolio_factor_exposure"
    )


def stress_scenario_pnl(weights: pd.Series, scenarios: pd.DataFrame, equity: float) -> pd.Series:
    """Linear cash P&L by scenario row given fractional asset shocks in each column."""
    w = _aligned_weights(weights, scenarios.columns)
    return pd.Series(
        positive(equity) * (frame(scenarios).to_numpy() @ w),
        index=scenarios.index,
        name="stress_scenario_pnl",
    )
