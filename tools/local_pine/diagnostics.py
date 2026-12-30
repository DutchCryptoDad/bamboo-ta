"""Diagnostic-only alternatives for the local PineTS 0.13.2 reference engine.

These values are never used as acceptance criteria or as compiler outputs.
"""

import numpy as np
import pandas as pd

from tools.validation_profiles import tolerance


def seeded_average(series, length, alpha=None):
    """SMA seed, then exponential updates. Missing rows leave state unchanged."""
    valid = series.dropna()
    if len(valid) < length:
        return pd.Series(np.nan, index=series.index)
    seed = valid.iloc[length - 1 :].copy()
    seed.iloc[0] = valid.iloc[:length].mean()
    return seed.ewm(alpha=alpha or 2 / (length + 1), adjust=False).mean().reindex(series.index)


def alternatives(frame, n, gaps=False):
    price = frame.close
    if gaps:
        x = price.mask(price == 3)
        delta = x.diff()
        up = seeded_average(delta.clip(lower=0), n, 1 / n)
        down = seeded_average(-delta.clip(upper=0), n, 1 / n)
        weights = np.arange(1.0, n + 1)
        wma = x.ffill().rolling(n).apply(lambda w: w @ weights / weights.sum(), raw=True)
        return {
            "ema": ("mean seed and blank gap rows", seeded_average(x, n)),
            "rma": ("blank gap rows", seeded_average(x, n, 1 / n)),
            "wma": (
                "carried window and blank gap rows",
                wma.where(x.notna() & (x.notna().cumsum() >= n)),
            ),
            "rsi": ("adjacent-bar differences only", 100 * up / (up + down)),
        }
    delta = price - frame.open
    crossed = ((delta > 0) & (delta.shift() <= 0)) | ((delta < 0) & (delta.shift() >= 0))
    high = frame.high.rolling(n).max()
    low = frame.low.rolling(n).min()
    previous = price.shift()
    tr = np.maximum(frame.high, previous) - np.minimum(frame.low, previous)
    ema = seeded_average(price, n)
    width = 1.5 * seeded_average(tr, n)
    macd = seeded_average(price, 12) - seeded_average(price, 26)
    signal = seeded_average(macd, 9)
    return {
        "ema": ("mean seed", ema),
        "cross": ("departure from equality", crossed.astype(float)),
        "highest": ("full window", price.rolling(n).max()),
        "lowest": ("full window", price.rolling(n).min()),
        "stoch": ("full window", 100 * (price - low) / (high - low).replace(0, np.nan)),
        "strict_tr": ("first high-low fallback", tr.fillna(frame.high - frame.low)),
        "basis": ("mean seed and joint channel warm-up", ema.where(width.notna())),
        "top": ("mean-seeded channel", ema + width),
        "bottom": ("mean-seeded channel", ema - width),
        "macd": ("mean-seeded fast and slow averages", macd),
        "signal": ("mean-seeded MACD and signal", signal),
        "hist": ("mean-seeded MACD and signal", macd - signal),
    }


def diagnose(frame, engine, metrics, n, gaps=False):
    """Require the alternative to explain every bar including the NA mask."""
    variants = alternatives(frame, n, gaps)
    budget = tolerance("external")
    results = {}
    for key, metric in metrics.items():
        if not metric["differences"]:
            continue
        if key not in variants:
            results[key] = dict(reason="unclassified", reproduced=False)
            continue
        label, variant = variants[key]
        match = np.isclose(variant, engine[key], rtol=budget.rtol, atol=budget.atol, equal_nan=True)
        results[key] = dict(
            reason=label, reproduced=bool(match.all()), remaining=int((~match).sum())
        )
    return results


def squeeze_diagnostic(frame, expected):
    """Test the first-range hypothesis separately from the verified Squeeze contract."""
    prior = frame.close.shift()
    tr = np.maximum(frame.high, prior) - np.minimum(frame.low, prior)
    width = 1.5 * tr.fillna(frame.high - frame.low).rolling(20).mean()
    band = 2 * frame.close.rolling(20).std(ddof=0)
    states = {"squeeze_on": band < width, "squeeze_off": band > width}
    states["squeeze_neutral"] = ~(states["squeeze_on"] | states["squeeze_off"])
    return dict(
        reason="first high-low fallback",
        reproduced=all(np.array_equal(states[k], expected[k]) for k in states),
    )
