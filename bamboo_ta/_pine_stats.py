"""Private rolling statistics for the second Pine expansion."""
import numpy as np
import pandas as pd

from bamboo_ta._rolling import _rolling_reduce
from bamboo_ta._wilder import seeded_rma


def ratio(a: pd.Series, b: pd.Series) -> pd.Series:
    return a / b.where(b != 0)


def rank(x: pd.Series, length: int) -> pd.Series:
    """Compare with prior bars. Unseeded values stay in the denominator."""
    # Encode absent observations above any finite value, then mask missing targets.
    values = x.fillna(np.finfo(float).max)
    counts = values.rolling(length + 1).rank(method="max") - 1
    return (counts * 100 / length).where(x.notna())


def rsi(x: pd.Series, length: int) -> pd.Series:
    delta = x.diff()
    gain = seeded_rma(delta.clip(lower=0), length)
    loss = seeded_rma(-delta.clip(upper=0), length)
    value = ratio(100 * gain, gain + loss)
    return value.mask(gain <= 1e-10, 0).mask(loss <= 1e-10, 100)


def ema(x: pd.Series, length: int) -> pd.Series:
    """Seed from the first length observations. Missing inputs skip the update."""
    values = x.to_numpy(dtype=float, na_value=np.nan)
    positions = np.flatnonzero(~np.isnan(values))
    result = np.full(len(values), np.nan)
    if positions.size >= length:
        observed = values[positions]
        value = observed[:length].mean()
        result[positions[length - 1]] = value
        alpha = 2.0 / (length + 1)
        for pos in positions[length:]:
            value += alpha * (values[pos] - value)
            result[pos] = value
    return pd.Series(result, index=x.index)


def weighted(x: pd.Series, length: int) -> pd.Series:
    """Batch independent window dot products without changing their order."""
    if length > len(x):
        return pd.Series(np.nan, index=x.index, dtype=float)
    weights = np.arange(1, length + 1, dtype=float)
    total = weights.sum()
    return _rolling_reduce(x, length, lambda block: np.vecdot(block, weights) / total)


def hull(x: pd.Series, length: int) -> pd.Series:
    fast = weighted(x, max(1, length // 2))
    return weighted(2 * fast - weighted(x, length), int(length ** 0.5))


def deviation(x: pd.Series, length: int) -> pd.Series:
    return _rolling_reduce(x, length, lambda block: block.std(axis=1))


def positive_log(x: pd.Series) -> pd.Series:
    return np.log(x.where(x > 0))
