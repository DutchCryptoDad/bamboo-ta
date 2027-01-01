"""Post-sample evaluation tools. Returns are fractional excess returns per observation."""

from __future__ import annotations

from itertools import combinations
from math import ceil, sqrt
from statistics import NormalDist

import numpy as np
import pandas as pd

from ._common import frame, integer, positive, probability, ratio, scalar, series, times


def purged_time_split(
    starts: pd.DatetimeIndex,
    ends: pd.DatetimeIndex,
    test_start: pd.Timestamp,
    test_end: pd.Timestamp,
) -> pd.DataFrame:
    """Assign labels starting inside [test_start, test_end] to test. Exclude overlapping training spans.

    If a test label ends past test_end the purge extends to its end. Train can include later rows.
    """
    if (
        len(times(starts, False)) != len(times(ends, False))
        or (ends < starts).any()
        or pd.isna(test_start)
        or pd.isna(test_end)
        or test_end < test_start
    ):
        raise ValueError("Check label and test boundaries")
    test = (starts >= test_start) & (starts <= test_end)
    if not test.any():
        raise ValueError("No test labels")
    train = (ends < test_start) | (starts > max(test_end, ends[test].max()))
    return pd.DataFrame({"train": train, "test": test, "purged": ~(test | train)}, index=starts)


def embargo_mask(index: pd.DatetimeIndex, test_end: pd.Timestamp, bars: int) -> pd.Series:
    """Flag the next bars observations strictly after the test boundary for exclusion."""
    if pd.isna(test_end):
        raise ValueError("Unknown boundary")
    start = times(index).searchsorted(test_end, side="right")
    mask = np.zeros(len(index), dtype=bool)
    mask[start : start + integer(bars, 0)] = True
    return pd.Series(mask, index=index, name="embargo_mask")


def walk_forward_windows(n: int, train: int, test: int, gap: int = 0) -> pd.DataFrame:
    """Rolling fixed-length train and disjoint test slices as zero-based half-open integer bounds.

    Omit an optional gap between sets and discard the final incomplete test.
    """
    m, a, b, g = integer(n), integer(train), integer(test), integer(gap, 0)
    left = np.arange(0, m - a - g - b + 1, b, dtype=int)
    return pd.DataFrame(
        {
            "train_start": left,
            "train_stop": left + a,
            "test_start": left + a + g,
            "test_stop": left + a + g + b,
        }
    )


def block_bootstrap_indices(
    n: int, block: int, replicates: int = 1000, seed: int = 0
) -> np.ndarray:
    """Circular moving-block bootstrap. Each seeded row indexes n observations with replacement."""
    if integer(block) > integer(n):
        raise ValueError("Block exceeds sample")
    rng = np.random.default_rng(integer(seed, 0))
    starts = rng.integers(n, size=(integer(replicates), ceil(n / block)))
    return ((starts[:, :, None] + np.arange(block)) % n).reshape(replicates, -1)[:, :n]


def bootstrap_metric_interval(
    returns: pd.Series,
    block: int = 5,
    replicates: int = 1000,
    confidence: float = 0.95,
    seed: int = 0,
    metric: str = "mean",
) -> pd.Series:
    """Circular block-bootstrap percentile interval for the arithmetic mean or median of returns."""
    x = series(returns).to_numpy()
    if metric not in ("mean", "median"):
        raise ValueError("Use mean or median")
    sample = x[block_bootstrap_indices(len(x), block, replicates, seed)]
    estimates = np.mean(sample, axis=1) if metric == "mean" else np.median(sample, axis=1)
    tail = (1 - probability(confidence)) / 2
    return pd.Series(np.quantile(estimates, [tail, 1 - tail]), index=["low", "high"], name=metric)


def _sharpe(returns: pd.Series) -> tuple[float, float]:
    r = series(returns, 4)
    if r.std() == 0:
        raise ValueError("Sharpe requires nonzero dispersion")
    sr = float(r.mean() / r.std())
    variance = 1 - r.skew() * sr + (r.kurt() + 2) * sr**2 / 4
    return sr, sqrt(positive(variance))


def deflated_sharpe(returns: pd.Series, trials: int, sharpe_std: float) -> float:
    """Bailey–López de Prado deflated Sharpe under a zero-mean null.

    Supply effective independent trial count and cross-trial standard deviation of per-period
    Sharpe ratios. Uses the expected maximum approximation and non-normal PSR adjustment.
    """
    n = integer(trials, 2)
    normal = NormalDist()
    gamma = 0.5772156649015329
    benchmark = scalar(sharpe_std, low=0) * (
        (1 - gamma) * normal.inv_cdf(1 - 1 / n) + gamma * normal.inv_cdf(1 - 1 / (n * np.e))
    )
    return probabilistic_sharpe(returns, benchmark)


def probabilistic_sharpe(returns: pd.Series, benchmark: float = 0.0) -> float:
    """Bailey–López de Prado probability estimate for exceeding a per-period Sharpe benchmark.

    Uses sample skew and excess kurtosis. Assumes independent excess returns, at least four.
    """
    sr, scale = _sharpe(returns)
    return NormalDist().cdf((sr - scalar(benchmark)) * sqrt(len(returns) - 1) / scale)


def backtest_overfitting_probability(data: pd.DataFrame, blocks: int = 4) -> float:
    """Combinatorially symmetric cross-validation of strategy columns ranked by mean return.

    Use equal contiguous blocks. Average tied in-sample winners and count out-of-sample
    midranks at or below the median. Cost grows combinatorially, so at most 14 blocks.
    """
    x = frame(data)
    if integer(blocks, 2) > 14 or blocks % 2 or len(x) % blocks or x.shape[1] < 2:
        raise ValueError("Use even equal blocks and at least two strategies")
    means = x.to_numpy().reshape(blocks, -1, x.shape[1]).mean(axis=1)
    fractions = []
    for selection in combinations(range(blocks), blocks // 2):
        train = np.zeros(blocks, dtype=bool)
        train[list(selection)] = True
        ins = means[train].mean(axis=0)
        ranks = pd.Series(means[~train].mean(axis=0)).rank().to_numpy()
        fractions.append((ranks[ins == ins.max()] <= (x.shape[1] + 1) / 2).mean())
    return float(np.mean(fractions))


def multiple_testing_fdr(pvalues: pd.Series) -> pd.Series:
    """Benjamini–Hochberg adjusted p-values, assuming independent or positively dependent tests."""
    p = series(pvalues)
    if not p.between(0, 1).all():
        raise ValueError("p-values must lie in [0,1]")
    order = np.argsort(p.to_numpy(), kind="stable")
    raw = p.to_numpy()[order] * len(p) / np.arange(1, len(p) + 1)
    adjusted = np.minimum.accumulate(raw[::-1])[::-1].clip(max=1)
    return pd.Series(adjusted[np.argsort(order)], index=p.index, name="adjusted_p")


def parameter_stability_map(data: pd.DataFrame, radius: int = 1) -> pd.DataFrame:
    """Mean absolute deviation from each grid cell among its square neighbors, excluding itself.

    Rows and columns represent ordered parameter levels. Lower values indicate flatter surfaces.
    """
    x = frame(data)
    r = integer(radius)
    values = x.to_numpy()
    out = np.full_like(values, np.nan)
    for i, j in np.ndindex(values.shape):
        neighbors = values[max(i - r, 0) : i + r + 1, max(j - r, 0) : j + r + 1]
        if neighbors.size > 1:
            out[i, j] = np.abs(neighbors - values[i, j]).sum() / (neighbors.size - 1)
    return pd.DataFrame(out, index=x.index, columns=x.columns)


def out_of_sample_decay(in_sample: float, out_of_sample: float) -> float:
    """Decrease in a higher-is-better metric relative to absolute training magnitude. NaN at zero."""
    return ratio(scalar(in_sample) - scalar(out_of_sample), abs(in_sample))


def minimum_track_record_length(
    returns: pd.Series, benchmark: float = 0.0, confidence: float = 0.95
) -> float:
    """Minimum independent observations for target probabilistic Sharpe under fixed sample moments.

    Uses Bailey–López de Prado PSR inversion. Returns infinity when benchmark is not exceeded.
    """
    sr, scale = _sharpe(returns)
    if probability(confidence) <= 0.5:
        raise ValueError("Require one-sided confidence above 0.5")
    if sr <= scalar(benchmark):
        return float("inf")
    return float(ceil(1 + (NormalDist().inv_cdf(confidence) * scale / (sr - benchmark)) ** 2))
