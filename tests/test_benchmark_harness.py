from __future__ import annotations

import json

import pandas as pd

from tools.benchmark_indicators import (
    CASES,
    THREAD_ENVIRONMENT,
    compare_benchmarks,
    deterministic_benchmark_ohlcv,
    run_case,
)


def test_deterministic_dataset_has_valid_ohlcv_contract() -> None:
    first = deterministic_benchmark_ohlcv(64)
    second = deterministic_benchmark_ohlcv(64)
    pd.testing.assert_frame_equal(first, second, check_exact=True)
    assert list(first.columns) == ["open", "high", "low", "close", "volume"]
    assert first.index.name == "row"
    assert (first["high"] >= first[["open", "close"]].max(axis=1)).all()
    assert (first["low"] <= first[["open", "close"]].min(axis=1)).all()
    assert (first["volume"] >= 0).all()
    assert set(THREAD_ENVIRONMENT) == {
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    }


def test_quick_case_records_runtime_and_peak_memory() -> None:
    result = run_case(CASES[0], rows=64, repeat=1)
    assert result["case"] == "direct_sma"
    assert result["rows"] == 64
    assert result["runtime_seconds"]["median"] >= 0
    assert result["peak_rss_delta_mib"]["median"] >= 0
    json.dumps(result, allow_nan=False)


def test_comparator_identifies_runtime_and_memory_regressions() -> None:
    reference = {
        "results": [
            {
                "case": "direct_sma",
                "rows": 1500,
                "runtime_seconds": {"median": 1.0},
                "peak_rss_delta_mib": {"median": 10.0},
            }
        ]
    }
    candidate = {
        "results": [
            {
                "case": "direct_sma",
                "rows": 1500,
                "runtime_seconds": {"median": 1.5},
                "peak_rss_delta_mib": {"median": 15.0},
            }
        ]
    }
    failures = compare_benchmarks(
        reference,
        candidate,
        runtime_limit=20,
        memory_limit=20,
    )
    assert len(failures) == 2


def test_optimization_profile_exercises_seven_distinct_indicators() -> None:
    from tools.benchmark_indicators import OPTIMIZATION_CASES, PROFILE_ROWS, _case_callable

    assert PROFILE_ROWS["optimization"] == (5_000,)
    assert len({case.indicators[0] for case in OPTIMIZATION_CASES}) == 7
    frame = deterministic_benchmark_ohlcv(510)
    for case in OPTIMIZATION_CASES:
        result = _case_callable(case, frame)()
        assert result.index.equals(frame.index)
