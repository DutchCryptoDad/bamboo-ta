"""Input checks and shared chart calculations for trailing windows."""

from numbers import Integral, Real

import numpy as np
import pandas as pd

from bamboo_ta._wilder import seeded_rma


def positive(**windows: int) -> None:
    for name, value in windows.items():
        if isinstance(value, bool) or not isinstance(value, Integral) or value < 1:
            raise ValueError(f"{name} must be a positive integer")


def bounded(value: float, lower: float, upper: float = np.inf) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not np.isfinite(value)
        or not lower <= value <= upper
    ):
        raise ValueError(f"Expected a finite value between {lower} and {upper}")


def chart_atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int) -> pd.Series:
    """Use the candle range when no previous close is available."""
    prior = close.shift()
    span = np.maximum(high, prior) - np.minimum(low, prior)
    return seeded_rma(span.where(prior.notna(), high - low), length)
