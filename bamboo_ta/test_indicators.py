"""Installed CLI for exercising one public Bamboo-TA indicator."""

from __future__ import annotations

import argparse
import difflib
import sys
from collections.abc import Sequence

import bamboo_ta as bta

from .testing import public_indicators


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run one exported Bamboo-TA indicator against bundled OHLCV data."
    )
    parser.add_argument("indicator", help="Public indicator function name")
    parser.add_argument(
        "timeframe", nargs="?", default="1d", help="Bundled timeframe (default: 1d)"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.indicator.startswith("research."):
        name = args.indicator.removeprefix("research.")
        if name not in bta.research.__all__:
            print(f"ERROR: Unknown research tool: {name}", file=sys.stderr)
            return 2
        print(f"Research example: {name} (synthetic inputs)")
        print(getattr(bta.research, name)(**bta.research.example(name)))
        return 0
    indicators = public_indicators()
    indicator = indicators.get(args.indicator)
    if indicator is None:
        message = f"Unknown public indicator: {args.indicator}"
        suggestions = difflib.get_close_matches(args.indicator, indicators, n=3)
        if suggestions:
            message += f". Did you mean: {', '.join(suggestions)}?"
        print(f"ERROR: {message}", file=sys.stderr)
        return 2

    print(f"Callable: {indicator.__module__}.{indicator.__name__}")
    print(f"Fixture: BTC_USDT-{args.timeframe}.json")
    try:
        bta.test_indicator(indicator, args.timeframe)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
