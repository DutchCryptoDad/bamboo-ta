"""SMA-seeded Wilder recurrence for explicit chart-compatible modes."""

import numpy as np
import pandas as pd


def seeded_rma(source: pd.Series, length: int) -> pd.Series:
    """Seed from the first length observed values, then skip missing updates."""
    if length <= 0:
        raise ValueError("length must be positive")
    observed = np.flatnonzero(source.notna().to_numpy())
    if observed.size < length:
        return pd.Series(np.nan, index=source.index, dtype=float)
    end = observed[length - 1]
    work = source.astype(float).copy()
    work.iloc[end] = work.iloc[: end + 1].mean()
    work.iloc[:end] = np.nan
    return work.ewm(alpha=1.0 / length, adjust=False, ignore_na=True).mean()
