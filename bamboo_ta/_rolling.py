"""Private window calculations shared by Bamboo TA indicators."""

from collections.abc import Callable

import numpy as np
import pandas as pd


def _rolling_reduce(
    series: pd.Series, length: int, reduce: Callable[[np.ndarray], np.ndarray]
) -> pd.Series:
    """Reduce complete finite windows in bounded blocks, preserving row order."""
    if length <= 0:
        raise ValueError("length must be positive")
    values = series.to_numpy(dtype=float, na_value=np.nan)
    output = np.full(len(values), np.nan)
    if length <= len(values):
        windows = np.lib.stride_tricks.sliding_window_view(values, length)
        # Limit the size of temporary arrays even on multi-year histories.
        block_size = max(1, 262144 // length)
        for start in range(0, len(windows), block_size):
            block = windows[start : start + block_size]
            valid = np.isfinite(block).all(axis=1)
            target = output[start + length - 1 : start + length - 1 + len(block)]
            if valid.any():
                target[valid] = reduce(block[valid])
    return pd.Series(output, index=series.index, name=series.name)


def _rolling_mad(series: pd.Series, length: int) -> pd.Series:
    """Mean absolute deviation about each complete window's own mean."""

    def deviation(rows: np.ndarray) -> np.ndarray:
        return np.abs(rows - rows.mean(axis=1, keepdims=True)).mean(axis=1)

    return _rolling_reduce(series, length, deviation)


def _rolling_wma(series: pd.Series, length: int) -> pd.Series:
    """Keep the per-window dot product, reusing the weights and denominator."""
    weights = np.arange(1, length + 1, dtype=float)
    denominator = weights.sum()
    return series.rolling(length).apply(
        lambda window: np.dot(window, weights) / denominator, raw=True
    )


def _linear_endpoint(length: int) -> Callable[[np.ndarray], float]:
    """Reuse the scaled degree-one polyfit matrix across independent solves."""
    design = np.vander(np.arange(length, dtype=float), 2)
    scale = np.sqrt((design * design).sum(axis=0))
    design /= scale
    rcond = length * np.finfo(float).eps

    def endpoint(values: np.ndarray) -> float:
        coefficients = np.linalg.lstsq(design, values, rcond=rcond)[0]
        return coefficients[1] / scale[1] + coefficients[0] / scale[0] * (length - 1)

    return endpoint
