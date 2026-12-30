#!/usr/bin/env python3
"""Validate public indicator docstrings against the repository contract."""

from __future__ import annotations

import importlib
import inspect
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

import bamboo_ta as bta  # noqa: E402


CATEGORIES = (
    "analytics",
    "pine_studies",
    "candles",
    "cycles",
    "momentum",
    "performance",
    "statistics",
    "trend",
    "utility",
    "volatility",
    "volume",
)
REQUIRED_SECTIONS = (
    "Name",
    "Description",
    "Sources",
    "Formula",
    "Availability",
    "Interpretation",
    "Column meaning + practical usage",
    "Parameters",
    "Returns",
    "Examples",
    "More info",
)
DISALLOWED_TEXT = {
    "if Series, or DataFrame if multiple": "ambiguous return contract",
    "Zero-line Crossover Strategy": "generic strategy example",
}


def section(docstring: str, heading: str) -> str:
    """Return one heading's body, stopping at the next top-level heading."""
    match = re.search(
        rf"(?ms)^{re.escape(heading)}(?:[ \t]*/[ \t]*Sources)?[ \t]*:"
        r"[ \t]*(?:\n)?(.*?)"
        r"(?=^[A-Z][A-Za-z +_/()-]*:\s*$|\Z)",
        docstring,
    )
    return inspect.cleandoc(match.group(1)) if match else ""


def validate_function(path: Path, function: object) -> list[str]:
    """Return contract violations for one primary indicator function."""
    errors: list[str] = []
    docstring = inspect.getdoc(function) or ""

    for heading in REQUIRED_SECTIONS:
        if not section(docstring, heading):
            errors.append(f"missing or empty {heading!r} section")

    parameters = section(docstring, "Parameters")
    description = section(docstring, "Description")
    for nested_heading in ("Parameters", "Returns", "Examples", "More info"):
        if f"{nested_heading}:" in description:
            errors.append(f"Description contains nested {nested_heading!r} heading")

    for name, parameter in inspect.signature(function).parameters.items():
        if parameter.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        if not re.search(rf"(?m)^\s*-\s*{re.escape(name)}(?:\s|\()", parameters):
            errors.append(f"parameter {name!r} is undocumented")

    examples = section(docstring, "Examples")
    returns = section(docstring, "Returns")
    function_name = function.__name__
    direct_call = re.search(rf"(?<![.\w]){re.escape(function_name)}\(", examples)
    if f"bta.{function_name}(" not in examples and not direct_call:
        errors.append("Examples does not call the documented indicator")
    if f"df.bta.{function_name}(" not in examples:
        errors.append("missing pandas accessor example")
    if (
        not re.search(rf"""pipeline.add\(["']{re.escape(function_name)}["']""", examples)
        or "pipeline.get_result(" not in examples
    ):
        errors.append("missing named pipeline example and raw result retrieval")
    method_count = len(re.findall(r"(?m)^\s*# Method \d+(?::|\s+[—-])", examples))
    if method_count < 3:
        errors.append("Examples provides fewer than three applicable call methods")
    dataframe_result = re.search(r"\b(?:pd\.|pandas\.)DataFrame\b", returns)
    is_row_filter = "same columns as the input" in returns
    direct_frame_assignment = re.search(r"(?m)^\s*[A-Za-z_]\w*\[(?:\[|columns\])", examples)
    separate_table = any(
        marker in examples
        for marker in (
            "Return the standalone analysis table",
            "Return a transformed or filtered DataFrame",
        )
    )
    if (
        dataframe_result
        and not is_row_filter
        and not direct_frame_assignment
        and not separate_table
    ):
        errors.append("DataFrame example does not show direct column assignment")

    for text, description in DISALLOWED_TEXT.items():
        if text in docstring:
            errors.append(f"contains {description}: {text!r}")

    return errors


def main() -> int:
    """Validate all category modules and print an actionable summary."""
    repository_root = ROOT
    package_root = repository_root / "bamboo_ta"
    failures: dict[Path, list[str]] = {}
    functions: dict[tuple[str, str], object] = {}

    for export_name in bta.__all__:
        function = getattr(bta, export_name, None)
        if inspect.isfunction(function) and function.__module__.startswith("bamboo_ta."):
            functions[(function.__module__, function.__name__)] = function

    for category in CATEGORIES:
        for path in sorted((package_root / category).glob("*.py")):
            if path.name.startswith("__"):
                continue
            module_name = f"bamboo_ta.{category}.{path.stem}"
            module = importlib.import_module(module_name)
            function = getattr(module, path.stem, None)
            if inspect.isfunction(function):
                functions[(module_name, function.__name__)] = function

    for (module_name, _), function in sorted(functions.items()):
        module = importlib.import_module(module_name)
        path = Path(inspect.getsourcefile(module) or "")
        errors = validate_function(path, function)
        if errors:
            key = Path(f"{path.relative_to(repository_root)}::{function.__name__}")
            failures[key] = errors

    for path, errors in failures.items():
        print(path)
        for error in errors:
            print(f"  - {error}")

    print(f"Checked {len(functions)} indicator functions.")
    print(f"Failures: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
