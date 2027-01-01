"""OHLCV checks. Datetime indexes label bar opens unless specified."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, duration, integer, positive, scalar, series, times

_FIELDS = ["open", "high", "low", "close", "volume"]


def ohlcv_integrity(data: pd.DataFrame) -> pd.DataFrame:
    """Return row flags for missing/non-finite fields, invalid high-low envelopes and negative volume.

    True denotes a defect. Malformed strings count as missing values.
    """
    x = data[_FIELDS].apply(pd.to_numeric, errors="coerce").astype(float)
    if x.shape[1] != 5:
        raise ValueError("Require one column per OHLCV field")
    return pd.DataFrame(
        {
            "nonfinite": ~np.isfinite(x).all(axis=1),
            "bad_range": (x.high < x[["open", "close", "low"]].max(axis=1))
            | (x.low > x[["open", "close", "high"]].min(axis=1)),
            "negative_volume": x.volume < 0,
        },
        index=x.index,
    )


def missing_candle_intervals(index: pd.DatetimeIndex, interval: str) -> pd.DatetimeIndex:
    """Expected opens absent between first and last open on a fixed grid. Off-grid rows raise."""
    idx = times(index)
    delta = duration(interval)
    if ((idx - idx[0]) % delta != pd.Timedelta(0)).any():
        raise ValueError("Off-grid observations")
    return pd.date_range(idx[0], idx[-1], freq=delta).difference(idx)


def duplicate_bar_conflicts(data: pd.DataFrame) -> pd.Series:
    """Flag every row sharing an index label with a different OHLCV record, counting missingness."""
    x = data[_FIELDS]
    counts = x.groupby(level=0, dropna=False).nunique(dropna=False)
    return counts.gt(1).any(axis=1).reindex(x.index).rename("duplicate_bar_conflicts")


def stale_price_runs(values: pd.Series, minimum: int = 3) -> pd.Series:
    """Flag rows from the minimum-th consecutive identical observed price, never earlier rows."""
    x = series(values)
    run = x.groupby(x.ne(x.shift()).cumsum()).cumcount() + 1
    return run.ge(integer(minimum)).rename("stale_price_runs")


def timestamp_jitter(index: pd.DatetimeIndex, interval: str) -> pd.Series:
    """Signed actual minus expected interval in seconds. First observation has no prior interval."""
    return (
        (times(index).to_series().diff() - duration(interval))
        .dt.total_seconds()
        .rename("timestamp_jitter")
    )


def incomplete_candle_mask(
    index: pd.DatetimeIndex, interval: str, as_of: pd.Timestamp
) -> pd.Series:
    """True for opens whose fixed-duration bar has not closed by as_of, including future bars."""
    return (bar_completion_ratio(index, interval, as_of) < 1).rename("incomplete_candle_mask")


def price_tick_violations(
    values: pd.Series, tick_size: float, tolerance: float = 1e-8
) -> pd.Series:
    """Flag prices farther than tolerance ticks from their nearest legal tick multiple."""
    ticks = series(values) / positive(tick_size)
    return (ticks.sub(ticks.round()).abs() > scalar(tolerance, low=0, high=0.5)).rename(
        "price_tick_violations"
    )


def volume_unit_check(
    base_volume: pd.Series, quote_volume: pd.Series, price: pd.Series, tolerance: float = 0.05
) -> pd.Series:
    """Flag quote amount outside relative tolerance of base volume times reference price.

    Use a volume-weighted reference for exact checks. A closing price is only an approximation.
    """
    aligned(base_volume, quote_volume, price)
    b, q, p = map(series, (base_volume, quote_volume, price))
    return (
        (b < 0) | (q < 0) | (p <= 0) | ((q - b * p).abs() > scalar(tolerance, low=0) * b * p)
    ).rename("volume_unit_check")


def extreme_return_flags(values: pd.Series, length: int = 20, threshold: float = 4.0) -> pd.Series:
    """Compare current simple return with preceding full window mean and sample deviation.

    Leading unready rows are false. Any departure from a constant history is flagged.
    """
    x = series(values)
    if (x <= 0).any():
        raise ValueError("Require positive prices")
    ret = x / x.shift() - 1
    prior = ret.shift().rolling(integer(length, 2))
    return ((ret - prior.mean()).abs() > positive(threshold) * prior.std()).rename(
        "extreme_return_flags"
    )


def session_coverage(index: pd.DatetimeIndex, interval: str) -> pd.Series:
    """Fraction of expected fixed-grid opens present for each local calendar day, including gaps.

    Requires a whole number of intervals per local day. First and last days are also scored in full.
    """
    idx = times(index)
    step = duration(interval)
    days = pd.date_range(idx[0].normalize(), idx[-1].normalize() + pd.DateOffset(days=1), freq="D")
    if ((idx - idx.normalize()) % step != pd.Timedelta(0)).any() or (
        (days[1:] - days[:-1]) % step != pd.Timedelta(0)
    ).any():
        raise ValueError("Require an interval aligned with local days")
    count = idx.normalize().value_counts().reindex(days[:-1], fill_value=0)
    return (count / ((days[1:] - days[:-1]) / step)).rename("session_coverage")


def data_freshness(index: pd.DatetimeIndex, as_of: pd.Timestamp) -> float:
    """Age in seconds of the most recent timestamp at or before as_of, NaN if absent."""
    idx = times(index)
    if pd.isna(as_of):
        raise ValueError("Unknown observation time")
    known = idx[idx <= as_of]
    return float((as_of - known[-1]).total_seconds()) if len(known) else float("nan")


def candle_revision_diff(original: pd.DataFrame, revised: pd.DataFrame) -> pd.DataFrame:
    """Boolean OHLCV differences on the union of timestamps. Missing or added rows flag all fields."""
    a, b = original[_FIELDS], revised[_FIELDS]
    if not a.index.is_unique or not b.index.is_unique:
        raise ValueError("Revisions require unique row labels")
    absent = a.index.symmetric_difference(b.index)
    a, b = a.align(b, join="outer")
    changed = a.ne(b).fillna(True) & ~(a.isna() & b.isna())
    changed.loc[absent, :] = True
    return changed


def bar_completion_ratio(index: pd.DatetimeIndex, interval: str, as_of: pd.Timestamp) -> pd.Series:
    """Elapsed share of each fixed interval since bar open, clipped to zero through one."""
    if pd.isna(as_of):
        raise ValueError("Unknown observation time")
    return pd.Series(
        (as_of - times(index)) / duration(interval), index=index, name="bar_completion_ratio"
    ).clip(0, 1)
