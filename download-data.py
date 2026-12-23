#!/usr/bin/env python3
"""Download recent Binance OHLCV candles in Bamboo-TA's JSON format."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import ccxt
except ImportError:  # pragma: no cover - depends on the caller's environment
    ccxt = None


DEFAULT_OUTPUT = Path("bamboo_ta/data/BTC_USDT-1d.json")
BINANCE_PAGE_LIMIT = 1_000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Download Binance spot OHLCV candles as compact JSON rows in "
            "[timestamp_ms, open, high, low, close, volume] order."
        ),
        epilog=(
            "Example: python download-data.py --dry-run\n"
            "Install the optional dependency with: python -m pip install -e '.[data]'"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--symbol", default="BTC/USDT", help="Binance spot symbol")
    parser.add_argument("--timeframe", default="1d", help="CCXT timeframe")
    parser.add_argument(
        "--limit",
        type=int,
        default=1_500,
        help="number of candles to save (default: 1500)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"destination JSON file (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--include-open-candle",
        action="store_true",
        help="include the current incomplete candle (excluded by default)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="download and validate without writing the output file",
    )
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    return args


def normalize_candle(candle: list[Any]) -> list[int | float]:
    if len(candle) < 6:
        raise ValueError(f"Binance returned an incomplete OHLCV row: {candle!r}")

    timestamp = int(candle[0])
    values = [float(value) for value in candle[1:6]]
    if timestamp < 0 or not all(math.isfinite(value) for value in values):
        raise ValueError(f"Binance returned an invalid OHLCV row: {candle!r}")
    if values[1] < values[2]:
        raise ValueError(f"Candle high is below its low: {candle!r}")
    if values[4] < 0:
        raise ValueError(f"Candle volume is negative: {candle!r}")
    return [timestamp, *values]


def download_candles(
    exchange: Any,
    symbol: str,
    timeframe: str,
    limit: int,
    include_open_candle: bool,
) -> list[list[int | float]]:
    if not exchange.has.get("fetchOHLCV"):
        raise RuntimeError("The configured Binance exchange does not support OHLCV data")

    timeframe_ms = int(exchange.parse_timeframe(timeframe) * 1_000)
    if timeframe_ms <= 0:
        raise ValueError(f"Invalid timeframe: {timeframe!r}")

    current_open = exchange.milliseconds() // timeframe_ms * timeframe_ms
    last_allowed = current_open if include_open_candle else current_open - timeframe_ms
    since = last_allowed - (limit - 1) * timeframe_ms
    candles_by_timestamp: dict[int, list[int | float]] = {}
    cursor = since

    while cursor <= last_allowed and len(candles_by_timestamp) < limit:
        remaining = limit - len(candles_by_timestamp)
        page_limit = min(BINANCE_PAGE_LIMIT, remaining)
        page = exchange.fetch_ohlcv(
            symbol,
            timeframe=timeframe,
            since=cursor,
            limit=page_limit,
        )
        if not page:
            break

        latest_timestamp = cursor - 1
        for raw_candle in page:
            candle = normalize_candle(raw_candle)
            timestamp = int(candle[0])
            latest_timestamp = max(latest_timestamp, timestamp)
            if since <= timestamp <= last_allowed:
                candles_by_timestamp[timestamp] = candle

        next_cursor = latest_timestamp + timeframe_ms
        if next_cursor <= cursor:
            raise RuntimeError("Binance pagination did not advance")
        cursor = next_cursor

    candles = sorted(candles_by_timestamp.values(), key=lambda row: row[0])[-limit:]
    if len(candles) != limit:
        raise RuntimeError(
            f"Requested {limit} candles but Binance returned {len(candles)} "
            f"for {symbol} {timeframe}"
        )
    if any(right[0] <= left[0] for left, right in zip(candles, candles[1:])):
        raise RuntimeError("Downloaded candle timestamps are not strictly increasing")
    return candles


def write_json_atomic(path: Path, candles: list[list[int | float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(candles, output, separators=(",", ":"), allow_nan=False)
            output.flush()
            os.fsync(output.fileno())
        temporary_path.replace(path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def main() -> int:
    args = parse_args()
    if ccxt is None:
        print(
            "Missing dependency: ccxt. Install it with "
            "`python -m pip install -e '.[data]'`.",
            file=sys.stderr,
        )
        return 2

    exchange = ccxt.binance(
        {
            "enableRateLimit": True,
            "options": {"defaultType": "spot"},
        }
    )

    try:
        exchange.load_markets()
        if args.symbol not in exchange.markets:
            raise ValueError(f"Unknown Binance spot symbol: {args.symbol}")
        candles = download_candles(
            exchange,
            args.symbol,
            args.timeframe,
            args.limit,
            args.include_open_candle,
        )
    except (ccxt.BaseError, RuntimeError, ValueError) as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        return 1
    finally:
        close = getattr(exchange, "close", None)
        if callable(close):
            close()

    first_timestamp = exchange.iso8601(candles[0][0])
    last_timestamp = exchange.iso8601(candles[-1][0])
    if args.dry_run:
        print(
            f"Validated {len(candles)} {args.symbol} {args.timeframe} candles "
            f"from {first_timestamp} through {last_timestamp}; no file written."
        )
        return 0

    write_json_atomic(args.output, candles)
    print(
        f"Wrote {len(candles)} {args.symbol} {args.timeframe} candles "
        f"from {first_timestamp} through {last_timestamp} to {args.output}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
