"""Named, offline research calls with heterogeneous result types."""

from collections.abc import Mapping
from inspect import signature
from typing import Any


def run_many(calls: Mapping[str, tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    """Evaluate named research calls in order, preserving native output types.

    Each entry supplies a unique result label, an exported research name and
    explicit keyword inputs. Validate all signatures before calling any tool.
    Unlike a candle pipeline, this never joins results onto the input frame.
    Callers should use only data available at the time of the analysis.
    """
    from bamboo_ta import research

    prepared = {}
    for alias, (name, kwargs) in calls.items():
        if not isinstance(alias, str) or not alias.strip():
            raise ValueError("Each research result requires a non-empty label")
        if name not in research.__all__:
            raise ValueError(f"Unknown research function: {name!r}")
        function = getattr(research, name)
        signature(function).bind(**kwargs)
        prepared[alias] = (function, dict(kwargs))
    return {key: fn(**params) for key, (fn, params) in prepared.items()}
