"""Installed CLI for strictly exercising every public Bamboo-TA indicator."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping, Sequence
from contextlib import redirect_stdout
from io import StringIO
from typing import Any

import bamboo_ta as bta

from .testing import public_indicator_registry


def run_all(
    timeframe: str = "1d",
    *,
    indicators: Mapping[str, Any] | None = None,
    runner: Callable[[Any, str], Any] = bta.test_indicator,
    verbose: bool = False,
) -> tuple[list[str], dict[str, str]]:
    """Run all supplied indicators and return passed names and failure details."""
    if indicators is None:
        registry = public_indicator_registry()
        indicators = registry.indicators
        failures = {name: reason for name, reason in registry.errors.items()}
    else:
        failures = {}
    passed: list[str] = []

    for position, (name, function) in enumerate(indicators.items(), start=1):
        print(f"[{position}/{len(indicators)}] {name}")
        capture = StringIO()
        try:
            with redirect_stdout(capture):
                runner(function, timeframe)
        except Exception as exc:
            failures[name] = f"{type(exc).__name__}: {exc}"
            print(f"  FAIL: {failures[name]}")
            if verbose and capture.getvalue():
                print(capture.getvalue().rstrip())
        else:
            passed.append(name)
            print("  PASS")
            if verbose and capture.getvalue():
                print(capture.getvalue().rstrip())
    return passed, failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run all public Bamboo-TA indicators.")
    parser.add_argument("timeframe", nargs="?", default="1d")
    parser.add_argument("--verbose", action="store_true", help="show each indicator's captured output")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    registry = public_indicator_registry()
    print(
        f"Registry: {len(registry.indicators)} indicators, "
        f"{len(registry.skipped)} skipped exports, {len(registry.errors)} errors"
    )
    for name, reason in registry.skipped.items():
        print(f"SKIP {name}: {reason}")
    passed, failures = run_all(
        args.timeframe, indicators=registry.indicators, verbose=args.verbose
    )
    # Research tools have heterogeneous inputs and must stay outside the
    # candle registry. Exercise each tool on its own deterministic fixture.
    from .research._examples import example

    for name in sorted(bta.research.__all__):
        try:
            getattr(bta.research, name)(**example(name))
        except Exception as exc:
            failures[f"research.{name}"] = f"{type(exc).__name__}: {exc}"
        else:
            passed.append(f"research.{name}")
    print(f"Research tools exercised: {len(bta.research.__all__)}")
    failures.update(registry.errors)
    print(
        f"SUMMARY: {len(passed)} passed, {len(registry.skipped)} skipped, "
        f"{len(failures)} failed"
    )
    if failures:
        print("Failures:", file=sys.stderr)
        for name, reason in failures.items():
            print(f"  {name}: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
