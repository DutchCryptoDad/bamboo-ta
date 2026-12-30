"""Independent Pine distribution and event-history checks."""

import numpy as np
import pandas as pd
import pytest

from tools.local_pine.parser import Blocked, compile_source
from tools.local_pine.runtime import evaluate
from tools.local_pine.verification import exercise
from tools.local_pine.verification_cases import PREFIX, DISTRIBUTION, distribution_case
from tools.validate_pine import datasets


def run(expr, prices):
    bars = pd.DataFrame(dict(open=0.0, high=20.0, low=0.0, close=prices, volume=1.0))
    return evaluate(bars, compile_source(PREFIX + f'plot({expr}, "x")')).x


def test_scalar_and_generated_code(tmp_path):
    bars, expected = distribution_case(datasets()["wave"])
    case = exercise(DISTRIBUTION, bars, expected, tmp_path / "distribution")
    assert case["graph_equal"] and not case["omitted"]
    assert case["formula"]["status"] == case["timing"]["status"] == "PASS"


@pytest.mark.parametrize(
    "p,nearest,linear",
    [(0, 1, 1), (20, 1, 1.5), (25, 2, 1.75), (50, 3, 3), (90, 5, 5), (100, 5, 5)],
)
def test_percentiles(p, nearest, linear):
    prices = [5.0, 2.0, 1.0, 4.0, 3.0, 1.0]
    for op, value in [("nearest_rank", nearest), ("linear_interpolation", linear)]:
        out = run(f"ta.percentile_{op}(close, length=5, percentage={p})", prices)
        assert out.iloc[:4].isna().all()
        assert out.iloc[4] == pytest.approx(value, abs=1e-12)
        assert run(f"ta.percentile_{op}(close, 1, {p})", prices).tolist() == prices
        assert run(f"ta.percentile_{op}(close, 3, {p})", [4.0, 4.0, 4.0]).iloc[-1] == 4.0


def test_variance_bias_and_gaps():
    prices = [1.0, 2.0, 0.0, 3.0, 0.0, 4.0]
    x = "close == 0 ? na : close"
    out = run(f"ta.variance({x}, 3)", prices)
    np.testing.assert_allclose(out, [np.nan] * 3 + [2 / 3] * 3, atol=1e-9, rtol=0)
    assert run("ta.variance(close, 3, biased=false)", [1.0, 2.0, 3.0]).iloc[2] == pytest.approx(
        1, abs=1e-12, rel=0
    )
    assert run("ta.variance(close, 1, false)", prices).isna().all()
    assert run("ta.variance(close, 3)", [1e10 + 1, 1e10 + 2, 1e10 + 3]).iloc[2] == pytest.approx(
        2 / 3
    )
    for op in ("nearest_rank", "linear_interpolation"):
        assert run(f"ta.percentile_{op}({x}, 3, 25)", prices).isna().all()


def test_event_history_including_missing_event_value():
    prices = [0.0, 1.0, 2.0, 0.0, 3.0, 0.0]
    np.testing.assert_equal(
        run("ta.barssince(close > 0)", prices).to_numpy(), [np.nan, 0, 0, 1, 0, 1]
    )
    expr = "ta.valuewhen(source=close == 2 ? na : close, occurrence=1, condition=close > 0)"
    np.testing.assert_equal(run(expr, prices).to_numpy(), [np.nan, np.nan, 1, 1, np.nan, np.nan])
    assert run("ta.barssince(false)", prices).isna().all()
    assert run("ta.valuewhen(true, close, 99)", prices).isna().all()
    np.testing.assert_equal(
        run("ta.valuewhen(close > 0, close, 0)", prices).to_numpy(), [np.nan, 1, 2, 2, 3, 3]
    )


@pytest.mark.parametrize(
    "expr",
    [
        "ta.variance(close, 0)",
        "ta.variance(close, 3, 1)",
        "ta.variance(close, 3, length=2)",
        "ta.valuewhen(true, close, -1)",
        "ta.valuewhen(true, close, 0.5)",
        "ta.barssince()",
        "ta.percentile_nearest_rank(close, 2, 101)",
        "ta.percentile_linear_interpolation(close, 5, -1)",
    ],
)
def test_bad_parameters(expr):
    with pytest.raises((Blocked, ValueError)):
        run(expr, [1.0, 2.0, 3.0])


def test_computed_fixed_arguments():
    prices = [1.0, 3.0, 2.0, 4.0, 5.0]
    value = run("ta.percentile_nearest_rank(close, math.max(3, 5), 100 - math.min(80, 90))", prices)
    assert value.iloc[-1] == 1
    assert run("ta.valuewhen(true, close, math.min(1, 2))", prices).iloc[-1] == 4
