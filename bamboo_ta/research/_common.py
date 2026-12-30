"""Shared guards for research functions. No implicit dropping or alignment."""

from __future__ import annotations

import math
from numbers import Integral, Real

import numpy as np
import pandas as pd


def scalar(x: float, *, low: float = -math.inf, high: float = math.inf) -> float:
    if (
        isinstance(x, (bool, np.bool_))
        or not isinstance(x, Real)
        or not math.isfinite(x)
        or not low <= x <= high
    ):
        raise ValueError(f"Expected a finite number in [{low}, {high}]")
    return float(x)


def positive(x: float) -> float:
    if scalar(x) <= 0:
        raise ValueError("Expected a positive value")
    return float(x)


def integer(n: int, minimum: int = 1) -> int:
    if not isinstance(n, Integral) or isinstance(n, bool) or n < minimum:
        raise ValueError(f"Expected an integer >= {minimum}")
    return int(n)


def probability(x: float) -> float:
    if not 0 < scalar(x) < 1:
        raise ValueError("Expected a probability strictly between 0 and 1")
    return float(x)


def series(values: pd.Series, minimum: int = 1) -> pd.Series:
    if not isinstance(values, pd.Series) or len(values) < minimum:
        raise ValueError(f"Expected a Series with at least {minimum} observations")
    if values.isna().to_numpy().any():
        raise ValueError("Missing input")
    values = values.astype(float)
    if not np.isfinite(values).all():
        raise ValueError("Input must be finite")
    return values


def event(flags: pd.Series) -> pd.Series:
    values = series(flags)
    if not values.isin([0, 1]).all():
        raise ValueError("Expected unambiguous binary flags")
    return values.astype(bool)


def aligned(*values: pd.Series | pd.DataFrame) -> None:
    if any(not x.index.equals(values[0].index) for x in values[1:]):
        raise ValueError("Input indexes must match exactly")


def frame(data: pd.DataFrame, minimum: int = 1) -> pd.DataFrame:
    if (
        not isinstance(data, pd.DataFrame)
        or len(data) < minimum
        or data.empty
        or not data.columns.is_unique
    ):
        raise ValueError("Expected a non-empty table with distinct columns and enough rows")
    if data.isna().to_numpy().any():
        raise ValueError("Missing input")
    values = data.astype(float)
    if not np.isfinite(values.to_numpy()).all():
        raise ValueError("Expected finite values")
    return values


def times(index: pd.DatetimeIndex, ordered: bool = True) -> pd.DatetimeIndex:
    if not isinstance(index, pd.DatetimeIndex) or index.empty or index.hasnans:
        raise ValueError("Provide known timestamps")
    if ordered and (not index.is_monotonic_increasing or not index.is_unique):
        raise ValueError("Time must increase strictly")
    return index


def duration(interval: str) -> pd.Timedelta:
    delta = pd.Timedelta(interval)
    if pd.isna(delta) or delta <= pd.Timedelta(0):
        raise ValueError("Expected a positive fixed interval")
    return delta


def ratio(a: float, b: float) -> float:
    return float(a / b) if b else math.nan
