"""Replay and provenance checks. Supply deterministic callbacks that preserve the input index."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from ._common import aligned, duration, integer, scalar, series, times

_Calculation = Callable[[pd.DataFrame], pd.Series | pd.DataFrame]


def _result(data: pd.DataFrame, calculation: _Calculation) -> pd.DataFrame:
    result = calculation(data.copy())
    if isinstance(result, pd.Series):
        result = result.to_frame()
    if (
        not isinstance(result, pd.DataFrame)
        or not result.shape[1]
        or not result.columns.is_unique
        or result.empty
    ):
        raise ValueError("Calculation must return a non-empty Series or DataFrame")
    aligned(result, data)
    return result


def _equal(left: pd.DataFrame, right: pd.DataFrame, atol: float) -> bool:
    if not left.columns.equals(right.columns):
        return False
    if atol == 0:
        return bool(left.equals(right))
    return bool(
        np.allclose(
            left.to_numpy(dtype=float, na_value=np.nan),
            right.to_numpy(dtype=float, na_value=np.nan),
            atol=scalar(atol, low=0),
            rtol=0,
            equal_nan=True,
        )
    )


def prefix_invariance(
    data: pd.DataFrame, calculation: _Calculation, minimum: int = 1, atol: float = 0.0
) -> pd.Series:
    """At each prefix end check every output so far against full calculation. False indicates drift.

    Defaults to exact pandas equality. Use nonzero absolute tolerance only for continuous outputs.
    """
    result = _result(data, calculation)
    if integer(minimum) > len(data):
        raise ValueError("No prefixes available")
    tests = [
        _equal(result.iloc[:i], _result(data.iloc[:i], calculation), atol)
        for i in range(minimum, len(data) + 1)
    ]
    return pd.Series(tests, index=data.index[minimum - 1 :], name="prefix_invariance")


def future_perturbation_check(
    data: pd.DataFrame, calculation: _Calculation, factor: float = 1.5, atol: float = 0.0
) -> pd.Series:
    """Multiply every possible future numeric suffix by factor and report whether each past is stable.

    Use a table of numeric market values. A pass cannot exclude leaks insensitive to scaling.
    """
    if scalar(factor, low=0) == 1 or len(data) < 2:
        raise ValueError("Need a non-identity perturbation and at least two rows")
    x = data.astype(float)
    expected = _result(x, calculation)
    stable = []
    for i in range(1, len(x)):
        changed = x.copy()
        changed.iloc[i:] *= factor
        stable.append(_equal(expected.iloc[:i], _result(changed, calculation).iloc[:i], atol))
    return pd.Series(stable, index=x.index[:-1], name="future_perturbation_check")


def warmup_convergence(
    data: pd.DataFrame, calculation: _Calculation, atol: float = 1e-9
) -> pd.Series:
    """Test last-row agreement for every trailing history length. Missing final values never pass."""
    reference = _result(data, calculation).iloc[-1:]
    tests = []
    for length in range(1, len(data) + 1):
        actual = _result(data.iloc[-length:], calculation).iloc[-1:]
        tests.append(not reference.isna().to_numpy().any() and _equal(reference, actual, atol))
    return pd.Series(
        tests, index=pd.RangeIndex(1, len(data) + 1, name="history"), name="warmup_convergence"
    )


def signal_availability_audit(observed: pd.DatetimeIndex, available: pd.DatetimeIndex) -> pd.Series:
    """Flag decisions made before the corresponding feature was available, matched by position."""
    return candle_confirmation_delay(observed, available).gt(0).rename("signal_availability_audit")


def index_alignment_report(left: pd.Index, right: pd.Index) -> dict[str, int | bool]:
    """Report exact sequence equality, unique unmatched labels and extra occurrences on either side."""
    return {
        "equal": left.equals(right),
        "left_only": len(left.difference(right)),
        "right_only": len(right.difference(left)),
        "left_duplicates": int(left.duplicated().sum()),
        "right_duplicates": int(right.duplicated().sum()),
    }


def indicator_cache_key(
    name: str, parameters: dict[str, Any], data: pd.DataFrame, version: str
) -> str:
    """Hash implementation version, name, JSON settings, ordered schema, index and pandas value hashes.

    Scope to the same runtime and primitive numeric data. Increment version after any formula change.
    """
    if not name or not version or data.empty or not data.columns.is_unique:
        raise ValueError("Require name, version and distinct columns")
    if isinstance(data.index, pd.DatetimeIndex):
        # Pandas defaults differ by version. Equal instants need identical keys.
        data = data.copy(deep=False)
        if hasattr(data.index, "as_unit"):
            data.index = data.index.as_unit("ns")
    meta = [
        name,
        version,
        parameters,
        data.columns.tolist(),
        list(map(str, data.dtypes)),
        str(data.index.dtype),
        data.index.names,
    ]
    digest = hashlib.sha256(json.dumps(meta, sort_keys=True, allow_nan=False).encode())
    digest.update(pd.util.hash_pandas_object(data, index=True).to_numpy().tobytes())
    return digest.hexdigest()


def signal_replay_diff(expected: pd.Series, actual: pd.Series) -> pd.DataFrame:
    """Return only disagreements at matching timestamps. Missing on both sides counts as equal."""
    aligned(expected, actual)
    same = expected.eq(actual).fillna(False) | (expected.isna() & actual.isna())
    return pd.DataFrame({"expected": expected, "actual": actual}).loc[~same]


def stale_feature_mask(
    decision: pd.DatetimeIndex, observed: pd.DatetimeIndex, max_age: str
) -> pd.Series:
    """Flag features older than max_age or dated after their paired decision."""
    age = -candle_confirmation_delay(decision, observed)
    return ((age < 0) | (age > duration(max_age).total_seconds())).rename("stale_feature_mask")


def candle_confirmation_delay(observed: pd.DatetimeIndex, available: pd.DatetimeIndex) -> pd.Series:
    """Signed seconds from event to knowable time. Positive means later confirmation."""
    if len(times(observed, False)) != len(times(available, False)):
        raise ValueError("Expected paired timestamps")
    return pd.Series(
        (available - observed).total_seconds(), index=observed, name="candle_confirmation_delay"
    )


def same_bar_order_ambiguity(
    high: pd.Series, low: pd.Series, stop: float, target: float
) -> pd.Series:
    """Flag bars containing both active levels. OHLC alone cannot establish their first-touch order."""
    aligned(high, low)
    lo, hi = sorted([scalar(stop), scalar(target)])
    if lo == hi or (series(low) > series(high)).any():
        raise ValueError("Invalid range or levels")
    return ((series(low) <= lo) & (series(high) >= hi)).rename("same_bar_order_ambiguity")


def parameter_alias_audit(parameters: dict[str, Any], aliases: dict[str, str]) -> dict[str, Any]:
    """Merge a flat alias-to-canonical map. Ignore null alias values and reject conflicting scalars."""
    if set(aliases) & set(aliases.values()):
        raise ValueError("Provide direct aliases only")
    result: dict[str, Any] = {}
    for key, value in parameters.items():
        name = aliases.get(key, key)
        if key in aliases and value is None:
            continue
        if name in result and result[name] != value:
            raise ValueError(f"Conflicting values for {name}")
        result[name] = value
    return result


def pipeline_dependency_check(dependencies: dict[str, list[str]]) -> list[str]:
    """Topologically order named steps after prerequisites. Missing inputs and cycles raise ValueError."""
    from graphlib import TopologicalSorter

    if any(item not in dependencies for inputs in dependencies.values() for item in inputs):
        raise ValueError("Unknown dependency")
    return list(TopologicalSorter(dependencies).static_order())
