"""Shared discovery and result-contract helpers for Bamboo-TA tooling."""

from __future__ import annotations

import inspect
import numbers
import types
from dataclasses import dataclass
from functools import wraps
from typing import Any, Union, get_args, get_origin, get_type_hints

import numpy as np
import pandas as pd


def sample_market_inputs(function: Any, frame: pd.DataFrame) -> dict[str, Any]:
    """Supply additional markets only for test calls, never in the live API.

    Build non-collinear paths from ordered OHLCV data. Each synthetic asset
    has a matching volume column. No future observation enters an earlier row.
    """
    if not function.__module__.startswith("bamboo_ta.analytics."):
        return {}
    params = inspect.signature(function).parameters
    extras = {"benchmark", "universe", "universe_volume"}.intersection(params)
    if not extras:
        return {}
    close = frame["close"]
    t = np.arange(len(frame))
    benchmark = (frame["open"] * (1 + 0.02 * np.sin(t * 0.71))).rename("beta")
    values = {
        "benchmark": benchmark,
        "universe": pd.DataFrame(
            {
                "alpha": close,
                "beta": benchmark,
                "gamma": frame["low"] * (1 + 0.04 * np.cos(t * 0.23)),
            }
        ),
        "universe_volume": pd.DataFrame(
            {
                "alpha": frame["volume"],
                "beta": frame["volume"] * (1.2 + np.sin(t * 0.71)),
                "gamma": frame["volume"] * (1.3 + np.cos(t * 0.23)),
            }
        ),
    }
    return {key: values[key] for key in sorted(extras)}


class SeriesAlignmentError(ValueError):
    """Raised when related Series inputs do not identify the same observations."""


def validate_series_alignment(function: Any) -> Any:
    """Wrap a public function with non-mutating Series index validation."""
    signature = inspect.signature(function)

    @wraps(function)
    def validated(*args: Any, **kwargs: Any) -> Any:
        bound = signature.bind_partial(*args, **kwargs)
        supplied: list[tuple[str, pd.Series]] = []
        for name, value in bound.arguments.items():
            if isinstance(value, pd.Series):
                supplied.append((name, value))
            elif isinstance(value, tuple):
                supplied.extend(
                    (f"{name}[{position}]", item)
                    for position, item in enumerate(value)
                    if isinstance(item, pd.Series)
                )

        if len(supplied) >= 2:
            reference_name, reference = supplied[0]
            for name, series in supplied[1:]:
                if len(series) != len(reference):
                    raise SeriesAlignmentError(
                        f"{function.__name__} requires aligned Series inputs: "
                        f"{reference_name} has length {len(reference)}, but {name} "
                        f"has length {len(series)}"
                    )
                if not series.index.equals(reference.index):
                    raise SeriesAlignmentError(
                        f"{function.__name__} requires identical indexes for Series inputs: "
                        f"{name} does not match {reference_name}"
                    )
        return function(*args, **kwargs)

    validated.__bta_series_alignment__ = True
    # Python 3.14 wraps copies __annotate__, which can be absent on adapters.
    validated.__annotations__ = dict(function.__annotations__)
    return validated


def has_multiple_series_parameters(function: Any) -> bool:
    """Return whether a callable declares at least two Series-capable inputs."""
    try:
        annotations = get_type_hints(function)
    except (NameError, TypeError):
        annotations = {}

    def contains_series(annotation: Any) -> bool:
        if annotation is pd.Series:
            return True
        origin = get_origin(annotation)
        if origin in (types.UnionType, Union):
            return any(contains_series(item) for item in get_args(annotation))
        return False

    return (
        sum(
            contains_series(annotations.get(param.name, param.annotation))
            for param in inspect.signature(function).parameters.values()
        )
        >= 2
    )


@dataclass(frozen=True)
class IndicatorRegistry:
    """Account for every top-level export considered by test/report tooling."""

    indicators: dict[str, Any]
    skipped: dict[str, str]
    errors: dict[str, str]


def public_indicator_registry(package: Any | None = None) -> IndicatorRegistry:
    """Build the authoritative indicator registry from ``bamboo_ta.__all__``."""
    if package is None:
        import bamboo_ta as package

    indicators: dict[str, Any] = {}
    skipped: dict[str, str] = {}
    errors: dict[str, str] = {}

    for name in dict.fromkeys(getattr(package, "__all__", ())):
        if not hasattr(package, name):
            errors[name] = "listed in __all__ but missing from the package"
            continue
        candidate = getattr(package, name)
        # Ownership checks below keep unrelated routines out of the registry.
        if not inspect.isroutine(candidate):
            skipped[name] = f"non-function export ({type(candidate).__name__})"
        elif candidate is getattr(package, "test_indicator", None):
            skipped[name] = "package test helper"
        elif not candidate.__module__.startswith("bamboo_ta."):
            skipped[name] = f"function is owned by {candidate.__module__}"
        else:
            indicators[name] = candidate

    return IndicatorRegistry(
        indicators=dict(sorted(indicators.items())),
        skipped=dict(sorted(skipped.items())),
        errors=dict(sorted(errors.items())),
    )


def public_indicators(package: Any | None = None) -> dict[str, Any]:
    """Return public indicator functions, failing on an invalid export registry."""
    registry = public_indicator_registry(package)
    if registry.errors:
        details = "; ".join(f"{name}: {reason}" for name, reason in registry.errors.items())
        raise RuntimeError(f"Invalid bamboo_ta.__all__ registry: {details}")
    return registry.indicators


def _resolved_return_annotation(function: Any) -> Any:
    try:
        return get_type_hints(function).get("return", inspect.Signature.empty)
    except (NameError, TypeError):
        return inspect.signature(function).return_annotation


def _matches_annotation(value: Any, annotation: Any) -> bool:
    if annotation in (inspect.Signature.empty, Any):
        return isinstance(value, (pd.Series, pd.DataFrame, np.ndarray, tuple, numbers.Number))
    if annotation is None or annotation is type(None):
        return value is None

    origin = get_origin(annotation)
    arguments = get_args(annotation)
    if origin in (types.UnionType, Union):
        return any(_matches_annotation(value, item) for item in arguments)
    if origin is tuple:
        if not isinstance(value, tuple):
            return False
        if len(arguments) == 2 and arguments[1] is Ellipsis:
            return all(_matches_annotation(item, arguments[0]) for item in value)
        return len(value) == len(arguments) and all(
            _matches_annotation(item, expected) for item, expected in zip(value, arguments)
        )
    if annotation is float:
        return isinstance(value, numbers.Real) and not isinstance(value, bool)
    if annotation is int:
        return isinstance(value, numbers.Integral) and not isinstance(value, bool)
    if annotation is np.ndarray:
        return isinstance(value, np.ndarray)
    if annotation is pd.Series:
        return isinstance(value, pd.Series)
    if annotation is pd.DataFrame:
        return isinstance(value, pd.DataFrame)
    try:
        return isinstance(value, annotation)
    except TypeError:
        return False


def validate_indicator_result(function: Any, result: Any) -> Any:
    """Validate a result against the indicator's declared return contract."""
    if result is None:
        raise ValueError("Indicator returned None")
    annotation = _resolved_return_annotation(function)
    if not _matches_annotation(result, annotation):
        expected = (
            annotation
            if annotation is not inspect.Signature.empty
            else "supported indicator output"
        )
        raise TypeError(
            "Unsupported indicator output type: "
            f"{type(result).__name__}; return contract expected {expected!r}"
        )
    return result
