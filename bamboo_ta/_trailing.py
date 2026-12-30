"""Causal building blocks for closed-candle studies."""

import numpy as np
import pandas as pd

from ._pine_series import highest, lowest
from ._pine_stats import ratio


def ema(values: pd.Series, length: int) -> pd.Series:
    """Start at the first observation and skip gaps in the update."""
    return values.ewm(span=length, adjust=False, ignore_na=True).mean()


def hold(up: pd.Series, down: pd.Series) -> pd.Series:
    """Keep the last event sign, with a neutral state before either event."""
    events = np.select([up, down], [1.0, -1.0], default=np.nan)
    return pd.Series(events, index=up.index).ffill().fillna(0)


def rescale(values: pd.Series, length: int) -> pd.Series:
    """Return position inside available extrema, leaving zero spans undefined."""
    floor = lowest(values, length)
    return ratio(values - floor, highest(values, length) - floor)
