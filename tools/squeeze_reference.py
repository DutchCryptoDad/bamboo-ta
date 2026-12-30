"""Independent scalar reference shared by tests and the Pine validation pilot."""

import statistics as stats

import numpy as np
import pandas as pd

COLUMNS = ["sqzmom", "squeeze_on", "squeeze_off", "squeeze_neutral"]


def reference(frame, bb_length=20, bb_mult=2.0, kc_length=20, kc_mult=1.5, use_true_range=True):
    """Use direct scalar ranges and an independent straight-line fit."""
    high, low, close = (frame[k].tolist() for k in ("high", "low", "close"))
    ranges, residuals, rows = [], [], []
    for i, price in enumerate(close):
        span = high[i] - low[i]
        if use_true_range and i:
            span = max(span, abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
        ranges.append(span)
        start = i + 1 - kc_length
        on = off = False
        value = np.nan
        if start >= 0:
            avg = stats.fmean(close[start : i + 1])
            residuals.append(
                price - (max(high[start : i + 1]) + min(low[start : i + 1]) + 2 * avg) / 4
            )
            if len(residuals) >= kc_length:
                slope, intercept = stats.linear_regression(range(kc_length), residuals[-kc_length:])
                value = intercept + (kc_length - 1) * slope
            if i + 1 >= bb_length and start >= int(use_true_range):
                sample = close[i + 1 - bb_length : i + 1]
                distance = abs(stats.fmean(sample) - avg)
                band = bb_mult * stats.pstdev(sample)
                channel = kc_mult * stats.fmean(ranges[start : i + 1])
                on = distance + band < channel
                off = distance + channel < band
        rows.append((value, int(on), int(off), int(not on and not off)))
    return pd.DataFrame(rows, columns=COLUMNS, index=frame.index)
