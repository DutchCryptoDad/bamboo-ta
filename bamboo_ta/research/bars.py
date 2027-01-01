"""Closed aggregation. Threshold bars never split a source row or emit unfinished tails."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ._common import aligned, duration, integer, positive, series, times
from .quality import _FIELDS, ohlcv_integrity


def _ohlcv(data: pd.DataFrame) -> pd.DataFrame:
    times(data.index)
    if ohlcv_integrity(data).to_numpy().any():
        raise ValueError("Invalid OHLCV observations")
    return data[_FIELDS].astype(float)


def resample_closed_ohlcv(
    data: pd.DataFrame, interval: str, source_interval: str, as_of: pd.Timestamp
) -> pd.DataFrame:
    """Aggregate regularly aligned open-labelled candles into complete close-labelled bars.

    Use fixed intervals on a UTC epoch grid. Drop incomplete groups including internal gaps.
    """
    x = _ohlcv(data)
    step = duration(source_interval)
    width = duration(interval)
    grid = x.index.tz_convert("UTC") if x.index.tz is not None else x.index
    if width % step or not grid.equals(grid.floor(step)) or pd.isna(as_of):
        raise ValueError("Check timestamps and integer aggregation factor")
    groups = x.groupby(higher_timeframe_availability(x.index, interval))
    result = groups.agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    return result[(groups.size() == width // step) & (result.index <= as_of)]


def align_asof_closed(values: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """Match each decision to its latest available close timestamp. Never backfill from the future."""
    times(values.index)
    return values.reindex(times(index), method="ffill")


def higher_timeframe_availability(index: pd.DatetimeIndex, interval: str) -> pd.DatetimeIndex:
    """Map opens to the next UTC bucket close. An open exactly at a boundary starts a new bar."""
    idx = times(index)
    step = duration(interval)
    utc = idx.tz_convert("UTC") if idx.tz is not None else idx
    result = utc.floor(step) + step
    return result.tz_convert(idx.tz) if idx.tz is not None else result


def rolling_time_window(values: pd.Series, window: str) -> pd.DataFrame:
    """Count, mean, low and high over irregular clock windows (now - window, now]."""
    times(values.index)
    return (
        series(values)
        .rolling(duration(window), closed="right")
        .agg(["count", "mean", "min", "max"])
    )


def _aggregate(x: pd.DataFrame, ends: list[int]) -> pd.DataFrame:
    labels = x.index.take(ends)
    if not ends:
        return x.iloc[:0].copy()
    selected = x.iloc[: ends[-1] + 1]
    groups = np.searchsorted(ends, np.arange(len(selected)))
    result = selected.groupby(groups).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    result.index = labels
    return result


def _threshold(x: pd.DataFrame, weights: np.ndarray, threshold: float) -> pd.DataFrame:
    target = positive(threshold)
    ends = []
    total = 0.0
    for i, weight in enumerate(weights):
        total += weight
        if abs(total) >= target:
            ends.append(i)
            total = 0.0
    return _aggregate(x, ends)


def volume_bars(data: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Accumulate closed OHLCV rows until cumulative volume meets threshold. Label at last input."""
    x = _ohlcv(data)
    return _threshold(x, x.volume.to_numpy(), threshold)


def dollar_bars(data: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Close each bar at threshold quote turnover estimated from close times base volume."""
    x = _ohlcv(data)
    if (x.close <= 0).any():
        raise ValueError("Require positive closing prices")
    return _threshold(x, (x.close * x.volume).to_numpy(), threshold)


def range_bars(data: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Group closed observations until the group's maximum high minus minimum low reaches threshold."""
    x = _ohlcv(data)
    width = positive(threshold)
    high, low = -np.inf, np.inf
    ends = []
    for i, (h, low_price_value) in enumerate(zip(x.high, x.low)):
        high, low = max(high, h), min(low, low_price_value)
        if high - low >= width:
            ends.append(i)
            high, low = -np.inf, np.inf
    return _aggregate(x, ends)


def _ticks(prices: pd.Series, sizes: pd.Series) -> tuple[pd.DataFrame, pd.Series]:
    aligned(prices, sizes)
    times(prices.index)
    p, v = series(prices), series(sizes)
    if (v <= 0).any():
        raise ValueError("Trade sizes must be positive")
    sign = np.sign(p.diff()).replace(0.0, np.nan).ffill().fillna(0.0)
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "volume": v}), sign


def tick_imbalance_bars(prices: pd.Series, sizes: pd.Series, threshold: int) -> pd.DataFrame:
    """Close at a fixed absolute signed tick count. Flat ticks inherit prior direction, initially zero."""
    x, sign = _ticks(prices, sizes)
    return _threshold(x, sign.to_numpy(), integer(threshold))


def volume_imbalance_bars(prices: pd.Series, sizes: pd.Series, threshold: float) -> pd.DataFrame:
    """Close at a fixed absolute net tick-signed volume. Tick direction carries through unchanged prices."""
    x, sign = _ticks(prices, sizes)
    return _threshold(x, (sign * x.volume).to_numpy(), threshold)


def trading_calendar_mask(index: pd.DatetimeIndex, sessions: pd.DatetimeIndex) -> pd.Series:
    """True if local date appears in supplied session dates. Intraday holidays require separate filtering."""
    idx = times(index)
    if idx.tz != times(sessions).tz:
        raise ValueError("Use one timezone")
    return pd.Series(
        idx.normalize().isin(sessions.normalize()), index=idx, name="trading_calendar_mask"
    )


def session_boundary_flags(index: pd.DatetimeIndex) -> pd.Series:
    """Mark the first observed bar of each local calendar day, including the first observation."""
    days = times(index).normalize()
    return pd.Series(~days.duplicated(), index=index, name="session_boundary_flags")
