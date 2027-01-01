#!/usr/bin/env python3
"""Reproducible Bamboo-TA runtime and peak-memory benchmarks.

Examples::

    python tools/benchmark_indicators.py run --profile quick --output /tmp/quick.json
    python tools/benchmark_indicators.py run --profile full --output benchmarks/results/full.json
    python tools/benchmark_indicators.py compare reference.json candidate.json
"""

from __future__ import annotations

import argparse
import gc
import importlib.metadata
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence


THREAD_ENVIRONMENT = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
}
for variable, value in THREAD_ENVIRONMENT.items():
    os.environ[variable] = value

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import psutil  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
if not __package__ and (ROOT / "bamboo_ta").is_dir():
    sys.path.insert(0, str(ROOT))

import bamboo_ta as bta  # noqa: E402
from bamboo_ta.strategy import IndicatorPipeline, bind_indicator_inputs  # noqa: E402
from bamboo_ta.testing import public_indicators, validate_indicator_result  # noqa: E402


SCHEMA_VERSION = 1
PROFILE_ROWS = {
    "quick": (1_500,),
    "optimization": (5_000,),
    "optimization-2": (5_000,),
    "full": (1_500, 100_000, 1_000_000),
}
PROFILE_REPEATS = {"quick": 2, "optimization": 3, "optimization-2": 3, "full": 3}


@dataclass(frozen=True)
class BenchmarkCase:
    name: str
    api: str
    indicators: tuple[str, ...]
    multiprocess: bool = False


CASES = (
    BenchmarkCase("direct_sma", "direct", ("simple_moving_average",)),
    BenchmarkCase("direct_rsi", "direct", ("relative_strength_index",)),
    BenchmarkCase("direct_atr", "direct", ("average_true_range",)),
    BenchmarkCase("direct_macd", "direct", ("moving_average_convergence_divergence",)),
    BenchmarkCase("direct_bollinger", "direct", ("bollinger_bands",)),
    BenchmarkCase("direct_obv", "direct", ("on_balance_volume",)),
    BenchmarkCase("direct_candles", "direct", ("candlestick_patterns",)),
    BenchmarkCase("accessor_rsi", "accessor", ("relative_strength_index",)),
    BenchmarkCase("accessor_atr", "accessor", ("average_true_range",)),
    BenchmarkCase("accessor_bollinger", "accessor", ("bollinger_bands",)),
    BenchmarkCase(
        "pipeline_sequential",
        "pipeline",
        ("relative_strength_index", "average_true_range", "bollinger_bands"),
    ),
    BenchmarkCase(
        "pipeline_multiprocess",
        "pipeline",
        ("relative_strength_index", "average_true_range", "bollinger_bands"),
        multiprocess=True,
    ),
)


OPTIMIZATION_CASES = tuple(
    BenchmarkCase(f"direct_{name}", "direct", (name,))
    for name in (
        "stochastic_momentum_index_mfi",
        "td_sequential",
        "ehlers_fisher_stochastic_center_of_gravity",
        "root_derivation_loop",
        "nadaraya_watson_smoothers",
        "vwap_divergence",
        "polynomial_regression_clustering",
    )
)


SECOND_OPTIMIZATION_CASES = tuple(
    BenchmarkCase(f"direct_{name}", "direct", (name,))
    for name in (
        "linear_regression_candles",
        "geometric_mean",
        "log_geometric_mean",
        "pivot_point_supertrend",
    )
)


def deterministic_benchmark_ohlcv(rows: int) -> pd.DataFrame:
    """Build deterministic valid OHLCV; generation is outside timed regions."""
    if rows < 32:
        raise ValueError("benchmark datasets require at least 32 rows")
    phase = np.arange(rows, dtype=np.float64)
    close = 100.0 + phase * 0.00035 + np.sin(phase / 7.0) * 2.5
    open_ = close + np.cos(phase / 11.0) * 0.2
    high = np.maximum(open_, close) + 1.0 + (phase % 7) * 0.02
    low = np.minimum(open_, close) - 1.0 - (phase % 5) * 0.02
    volume = 1_000.0 + (phase % 41) * 17.0 + np.sin(phase / 13.0) * 25.0
    return pd.DataFrame(
        {
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        },
        index=pd.RangeIndex(rows, name="row"),
    )


def _case_callable(case: BenchmarkCase, frame: pd.DataFrame) -> Callable[[], Any]:
    registry = public_indicators()
    if case.api == "direct":
        name = case.indicators[0]
        function = registry[name]
        kwargs = bind_indicator_inputs(function, frame)

        def direct() -> Any:
            return validate_indicator_result(function, function(**kwargs))

        return direct

    if case.api == "accessor":
        name = case.indicators[0]

        def accessor() -> Any:
            return frame.bta._call_indicator(name)

        return accessor

    if case.api == "pipeline":

        def pipeline_call() -> Any:
            pipeline = IndicatorPipeline(f"benchmark-{case.name}")
            for name in case.indicators:
                pipeline.add(name)
            return pipeline.run(
                frame,
                multiprocess=case.multiprocess,
                num_processes=2 if case.multiprocess else None,
                show_progress=False,
            )

        return pipeline_call
    raise ValueError(f"unknown benchmark API: {case.api}")


def _measure_peak_rss(call: Callable[[], Any]) -> tuple[Any, float, float]:
    process = psutil.Process()

    def process_tree_rss() -> int:
        processes = [process]
        try:
            processes.extend(process.children(recursive=True))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        total = 0
        for current in processes:
            try:
                total += current.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return total

    baseline = process_tree_rss()
    peak = baseline
    stop = threading.Event()

    def sample() -> None:
        nonlocal peak
        while not stop.wait(0.001):
            peak = max(peak, process_tree_rss())

    monitor = threading.Thread(target=sample, name="benchmark-rss", daemon=True)
    monitor.start()
    started = time.perf_counter()
    try:
        result = call()
    finally:
        elapsed = time.perf_counter() - started
        peak = max(peak, process_tree_rss())
        stop.set()
        monitor.join(timeout=1)
    return result, elapsed, max(0, peak - baseline) / (1024 * 1024)


def run_case(case: BenchmarkCase, rows: int, repeat: int) -> dict[str, Any]:
    """Run one case; input construction and warm-up are excluded from timing."""
    frame = deterministic_benchmark_ohlcv(rows)
    call = _case_callable(case, frame)
    warmup, _, peak_rss_mib = _measure_peak_rss(call)
    if warmup is None:
        raise RuntimeError(f"{case.name} warm-up returned None")
    del warmup
    gc.collect()

    durations: list[float] = []
    for _ in range(repeat):
        started = time.perf_counter()
        result = call()
        elapsed = time.perf_counter() - started
        if result is None:
            raise RuntimeError(f"{case.name} returned None")
        durations.append(elapsed)
        del result
        gc.collect()

    return {
        "case": case.name,
        "api": case.api,
        "indicators": list(case.indicators),
        "multiprocess": case.multiprocess,
        "rows": rows,
        "repeat": repeat,
        "runtime_seconds": {
            "median": statistics.median(durations),
            "minimum": min(durations),
            "maximum": max(durations),
            "samples": durations,
        },
        "peak_rss_delta_mib": {
            "median": peak_rss_mib,
            "maximum": peak_rss_mib,
            "samples": [peak_rss_mib],
        },
    }


def _cold_import_seconds(repeat: int = 3) -> dict[str, Any]:
    samples: list[float] = []
    with tempfile.TemporaryDirectory(prefix="bamboo-ta-import-") as workdir:
        for _ in range(repeat):
            started = time.perf_counter()
            subprocess.run(
                [sys.executable, "-c", "import bamboo_ta"],
                cwd=workdir,
                check=True,
                capture_output=True,
                text=True,
            )
            samples.append(time.perf_counter() - started)
    return {"median": statistics.median(samples), "samples": samples}


def environment_metadata(artifact_kind: str) -> dict[str, Any]:
    return {
        "artifact_kind": artifact_kind,
        "bamboo_ta_version": importlib.metadata.version("bamboo-ta"),
        "bamboo_ta_location": str(Path(bta.__file__).resolve()),
        "python": sys.version,
        "python_executable": sys.executable,
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "psutil": psutil.__version__,
        "thread_environment": {name: os.environ[name] for name in THREAD_ENVIRONMENT},
    }


def run_benchmarks(
    *,
    profile: str,
    rows: Sequence[int] | None,
    repeat: int | None,
    artifact_kind: str,
) -> dict[str, Any]:
    selected_rows = tuple(rows or PROFILE_ROWS[profile])
    selected_repeat = repeat or PROFILE_REPEATS[profile]
    results: list[dict[str, Any]] = []
    skips: list[dict[str, Any]] = []
    cases = {
        "optimization": OPTIMIZATION_CASES,
        "optimization-2": SECOND_OPTIMIZATION_CASES,
    }.get(profile, CASES)
    total = len(selected_rows) * len(cases)
    position = 0
    for row_count in selected_rows:
        for case in cases:
            position += 1
            if case.multiprocess and row_count > 100_000:
                reason = (
                    "multiprocessing is capped at 100000 rows to avoid duplicating a 1M-row frame"
                )
                print(f"[{position}/{total}] SKIP {case.name} rows={row_count}: {reason}")
                skips.append({"case": case.name, "rows": row_count, "reason": reason})
                continue
            print(f"[{position}/{total}] {case.name} rows={row_count}")
            results.append(run_case(case, row_count, selected_repeat))

    return {
        "schema_version": SCHEMA_VERSION,
        "profile": profile,
        "rows": list(selected_rows),
        "repeat": selected_repeat,
        "environment": environment_metadata(artifact_kind),
        "cold_import_seconds": _cold_import_seconds(),
        "results": results,
        "skips": skips,
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _result_key(entry: dict[str, Any]) -> tuple[str, int]:
    return entry["case"], int(entry["rows"])


def compare_benchmarks(
    reference: dict[str, Any],
    candidate: dict[str, Any],
    *,
    runtime_limit: float,
    memory_limit: float,
) -> list[str]:
    reference_results = {_result_key(item): item for item in reference["results"]}
    candidate_results = {_result_key(item): item for item in candidate["results"]}
    failures: list[str] = []
    for key, expected in reference_results.items():
        if key not in candidate_results:
            failures.append(f"{key[0]} rows={key[1]}: missing candidate result")
            continue
        actual = candidate_results[key]
        for metric, limit in (
            ("runtime_seconds", runtime_limit),
            ("peak_rss_delta_mib", memory_limit),
        ):
            baseline = float(expected[metric]["median"])
            observed = float(actual[metric]["median"])
            if math.isclose(baseline, 0.0, abs_tol=1e-12):
                continue
            change = ((observed - baseline) / baseline) * 100.0
            if change > limit:
                failures.append(
                    f"{key[0]} rows={key[1]} {metric}: "
                    f"{change:.2f}% regression exceeds {limit:.2f}%"
                )
    extra = set(candidate_results).difference(reference_results)
    if extra:
        print(f"Candidate contains {len(extra)} additional benchmark result(s).")
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="record runtime and peak-memory measurements")
    run.add_argument("--profile", choices=sorted(PROFILE_ROWS), default="quick")
    run.add_argument("--rows", type=int, action="append", help="override profile row counts")
    run.add_argument("--repeat", type=int, help="override repetitions per case")
    run.add_argument("--output", type=Path, required=True)
    run.add_argument(
        "--artifact-kind",
        choices=("checkout", "pure-wheel"),
        default="checkout",
    )

    compare = subparsers.add_parser("compare", help="fail on measured regressions")
    compare.add_argument("reference", type=Path)
    compare.add_argument("candidate", type=Path)
    compare.add_argument("--max-runtime-regression-pct", type=float, default=20.0)
    compare.add_argument("--max-memory-regression-pct", type=float, default=20.0)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        payload = run_benchmarks(
            profile=args.profile,
            rows=args.rows,
            repeat=args.repeat,
            artifact_kind=args.artifact_kind,
        )
        _write_json(args.output, payload)
        print(
            f"Benchmark complete: {len(payload['results'])} result(s), "
            f"{len(payload['skips'])} skip(s)."
        )
        print(f"Report: {args.output}")
        return 0

    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    failures = compare_benchmarks(
        reference,
        candidate,
        runtime_limit=args.max_runtime_regression_pct,
        memory_limit=args.max_memory_regression_pct,
    )
    if failures:
        print("Benchmark regression(s):", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    print("Benchmark comparison passed with no configured regressions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
