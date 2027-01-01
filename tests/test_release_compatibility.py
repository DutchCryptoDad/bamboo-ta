"""Frozen 1.3.4 checks run without Git, network or an older installed package."""

import gzip
import inspect
import json
from pathlib import Path

import pytest

from tools import indicator_baselines as baselines

ROOT = Path(__file__).parent / "baselines"


def test_original_default_contracts():
    # The ordinary baseline suite checks live results against these very same
    # references with absolute tolerance 1e-9. Pin them across regenerations.
    frozen = json.loads((ROOT / "release_1_3_4.json").read_text())
    manifest = json.loads(baselines.MANIFEST_PATH.read_text())
    assert frozen["input"] == manifest["input"]
    changes = {
        name
        for name, digest in frozen["hashes"].items()
        if manifest["indicators"][name]["result_sha256"] != digest
    }
    assert changes == {
        "get_min_max",
        "ichimoku_cloud",
        "polynomial_regression_clustering",
        "volumatic_variable_index_dynamic_average",
    }


with gzip.open(ROOT / "parameters_1_3_4.json.gz", "rt") as source:
    CASES = json.load(source)


@pytest.mark.parametrize("name", sorted(CASES))
def test_original_non_default_parameters(name):
    case = CASES[name]
    func = baselines.public_indicators()[name]
    plan = baselines.build_call_plan(func, baselines.deterministic_ohlcv())
    bound = inspect.signature(func).bind(*plan.args, **plan.kwargs)
    bound.arguments.update(case["params"])
    baselines.compare_result(case["result"], func(*bound.args, **bound.kwargs), path=name)
    (key,) = case["params"]
    value = bound.arguments.pop(key)
    bound.arguments["length"] = value
    baselines.compare_result(case["result"], func(*bound.args, **bound.kwargs), path=name)


def test_safe_forecast_matches_full_window_model():
    import numpy as np
    from bamboo_ta.trend.adaptive_harmonic_forecast import _fit_window, adaptive_harmonic_forecast

    prices = baselines.deterministic_ohlcv().close.iloc[:160]
    for size, horizon, count, minimum in [(100, 50, 5, 10), (43, 8, 3, 7)]:
        safe = adaptive_harmonic_forecast(prices, size, horizon, count, minimum, lookahead=False)
        assert safe.iloc[: size - 1].isna().all().all()
        for end in (size, size + 1, len(prices)):
            window = prices.iloc[end - size : end].to_numpy()
            fit, trend, slope, values, directions, reversals, periods = _fit_window(
                window, minimum, count, horizon
            )
            expected = [fit[-1], trend[-1], slope, *values, *directions, *reversals, *periods]
            np.testing.assert_array_equal(safe.iloc[end - 1].to_numpy(), expected)
