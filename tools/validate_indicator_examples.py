#!/usr/bin/env python3
"""Execute complete and independently numbered indicator docstring examples."""

from __future__ import annotations

import importlib
import inspect
import re
import warnings
from contextlib import redirect_stdout
from io import StringIO
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

import bamboo_ta as bta
from tools.validate_indicator_docstrings import CATEGORIES, section


def discover_functions() -> dict[tuple[str, str], object]:
    """Return exported and filename-primary indicator functions."""
    functions: dict[tuple[str, str], object] = {}
    for name in bta.__all__:
        function = getattr(bta, name, None)
        if inspect.isfunction(function) and function.__module__.startswith("bamboo_ta."):
            functions[(function.__module__, function.__name__)] = function

    for category in CATEGORIES:
        for path in sorted((ROOT / "bamboo_ta" / category).glob("*.py")):
            if path.name.startswith("__"):
                continue
            module_name = f"bamboo_ta.{category}.{path.stem}"
            module = importlib.import_module(module_name)
            function = getattr(module, path.stem, None)
            if inspect.isfunction(function):
                functions[(module_name, function.__name__)] = function
    return functions


def sample_ohlcv() -> pd.DataFrame:
    """Build deterministic OHLCV data long enough for default lookbacks."""
    index = pd.date_range("2024-01-01", periods=1200, freq="h")
    phase = np.arange(1200, dtype=float)
    close = pd.Series(100 + phase * 0.03 + np.sin(phase / 5) * 3, index=index)
    return pd.DataFrame(
        {
            "open": close.shift(1).fillna(close.iloc[0]),
            "high": close + 1.5 + np.sin(phase / 11) * 0.2,
            "low": close - 1.5 - np.cos(phase / 13) * 0.2,
            "close": close,
            "volume": pd.Series(1000 + (phase % 37) * 20, index=index),
        }
    )


def main() -> int:
    """Execute complete examples and each numbered method independently."""
    warnings.simplefilter("ignore")
    functions = discover_functions()
    base = sample_ohlcv()
    failures: list[str] = []

    method_heading = re.compile(r"(?m)^# Method \d+(?::|\s+[—-]).*$")
    method_stop = re.compile(
        r"(?m)^# (?:Method \d+(?::|\s+[—-])|Practical usage:).*$"
    )
    method_total = 0

    for (_, name), function in sorted(functions.items()):
        example = section(inspect.getdoc(function) or "", "Examples")
        try:
            with redirect_stdout(StringIO()):
                exec(example, {"df": base.copy(deep=True)})
        except Exception as exc:
            failures.append(
                f"{function.__module__}::{name}::complete::{type(exc).__name__}::{exc}"
            )

        headings = list(method_heading.finditer(example))
        if not headings:
            continue
        preamble = example[: headings[0].start()].rstrip()
        for heading in headings:
            following = method_stop.search(example, heading.end())
            end = following.start() if following else len(example)
            block = example[heading.start() : end].strip()
            method_total += 1
            try:
                with redirect_stdout(StringIO()):
                    exec(f"{preamble}\n\n{block}", {"df": base.copy(deep=True)})
            except Exception as exc:
                failures.append(
                    f"{function.__module__}::{name}::{heading.group(0)}::"
                    f"{type(exc).__name__}::{exc}"
                )

    for failure in failures:
        print(failure)
    print(f"Executed {len(functions)} complete Examples blocks.")
    print(f"Executed {method_total} numbered methods independently.")
    print(f"Failures: {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
