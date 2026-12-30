"""Bamboo TA Indicator Browser 2.0. Run bta-start-here or bta-start-here --help."""

from __future__ import annotations

import io
import importlib
import sys
from contextlib import redirect_stderr, redirect_stdout
from functools import lru_cache
from pathlib import Path
from typing import Any


PACKAGE_DIR = Path(__file__).resolve().parent
# ``python bamboo_ta/start_here.py`` puts the package directory, rather than
# its parent, on sys.path. Add the repository/package parent so absolute
# ``bamboo_ta`` imports work for direct development execution as well as for
# installed console entry points.
if __package__ in (None, ""):
    package_parent = str(PACKAGE_DIR.parent)
    if package_parent not in sys.path:
        sys.path.insert(0, package_parent)


@lru_cache(maxsize=1)
def _indicator_catalog() -> dict[str, dict[str, Any]]:
    """Return all public indicators grouped by their owning category."""
    from bamboo_ta.testing import public_indicator_registry

    registry = public_indicator_registry()
    if registry.errors:
        details = "; ".join(f"{name}: {reason}" for name, reason in registry.errors.items())
        raise RuntimeError(f"Invalid bamboo_ta public indicator registry: {details}")

    catalog: dict[str, dict[str, Any]] = {}
    for name, function in registry.indicators.items():
        module_parts = function.__module__.split(".")
        if len(module_parts) < 2 or module_parts[0] != "bamboo_ta":
            continue
        category = module_parts[1]
        catalog.setdefault(category, {})[name] = function

    return {
        category: dict(sorted(indicators.items()))
        for category, indicators in sorted(catalog.items())
    }


def _discover_categories() -> list[str]:
    """Return categories that own at least one public indicator."""
    return [*list(_indicator_catalog()), "research"]


def _discover_indicators(category: str) -> list[str]:
    """Return every public indicator function owned by a category."""
    if category == "research":
        from bamboo_ta import research

        return sorted(research.__all__)
    return list(_indicator_catalog().get(category, {}))


def _resolve_indicator(category: str, indicator: str) -> Any | None:
    """Resolve a public indicator from the cached catalog."""
    if category == "research":
        from bamboo_ta import research

        return getattr(research, indicator) if indicator in research.__all__ else None
    return _indicator_catalog().get(category, {}).get(indicator)


def _load_indicator_doc(category: str, indicator: str) -> str:
    indicator_func = _resolve_indicator(category, indicator)
    if indicator_func is None:
        return f"Public indicator '{category}.{indicator}' was not found."

    # A module can expose several indicators or only a short source credit.
    doc = (indicator_func.__doc__ or "").strip()
    if doc:
        return doc

    module_name = indicator_func.__module__
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Could not import {module_name}.\n\nError:\n{exc}"

    doc = (module.__doc__ or "").strip()
    if doc:
        return doc

    return "Sorry, No information currently available for this indicator."


def _run_indicator_test(category: str, indicator: str, timeframe: str = "1d") -> str:
    try:
        import bamboo_ta as bta
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Could not import bamboo_ta.\n\nError:\n{exc}"

    indicator_func = _resolve_indicator(category, indicator)
    if indicator_func is None:
        return f"Public indicator '{category}.{indicator}' was not found."
    module_name = indicator_func.__module__

    buffer = io.StringIO()
    try:
        with redirect_stdout(buffer), redirect_stderr(buffer):
            if category == "research":
                from bamboo_ta.research._examples import example

                print(indicator_func(**example(indicator)))
            else:
                bta.test_indicator(indicator_func, timeframe=timeframe)
    except Exception as exc:  # pragma: no cover - interactive surface
        return f"Test execution failed for {module_name}.{indicator}.\n\nError:\n{exc}"

    output = buffer.getvalue().strip()
    return output if output else "No output"


def main(argv: list[str] | None = None) -> int:
    from bamboo_ta.browser.cli import main as browse

    return browse(argv)


if __name__ == "__main__":
    raise SystemExit(main())
