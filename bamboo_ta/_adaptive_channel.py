"""Variable average shared by progressive and OTT channels."""

import numpy as np
import pandas as pd
from ._pine_stats import ratio


def variable_mean(price: pd.Series, length: int) -> pd.Series:
    """Apply the absolute nine-change CMO as an exponential gain, starting at zero."""
    move = price.diff().fillna(0.0)
    gain = ratio(move.rolling(9).sum().abs(), move.abs().rolling(9).sum()).fillna(0.0) * (
        2 / (length + 1)
    )
    result = np.zeros(len(price))
    prior = 0.0
    for i, (x, k) in enumerate(zip(price, gain)):
        prior = (x * k if np.isfinite(x) else 0.0) + (1 - k) * prior
        result[i] = prior
    return pd.Series(result, index=price.index)
