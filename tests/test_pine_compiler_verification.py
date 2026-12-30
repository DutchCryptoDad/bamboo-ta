"""Verification-harness contracts, independent of the private archive and Node."""

import numpy as np
import pandas as pd
import pytest

from tools import validate_pine as pine
from tools.local_pine.extensions import TUPLES
from tools.local_pine.parser import ARITY
from tools.local_pine.verification import compare, exercise, mutations, route_checks
from tools.local_pine.verification_cases import (
    ORDER,
    SIGNAL_STUDY,
    DISTRIBUTION,
    bamboo,
    boundary_case,
    missing_case,
    scalar,
    signal_reference,
    study,
)
from tools.verify_pine_compiler import matrix, verdict


@pytest.mark.parametrize("n", [5, 14])
def test_probe_against_two_independent_references(tmp_path, n):
    frame = pine.datasets()["btc"].iloc[:160]
    case = exercise(
        study(n), frame, scalar(frame, n)[ORDER], tmp_path / "probe", bamboo=bamboo(frame, n)
    )
    assert case["graph_equal"] and not case["omitted"]
    assert case["timing"]["status"] == "PASS"
    assert case["bamboo_legacy"]["status"] == "PASS"
    differences = {k for k, m in case["bamboo"]["outputs"].items() if m["status"] != "MATCH"}
    assert differences == {"ema", "macd", "signal", "hist"}
    assert case["formula"]["status"] == "PASS"
    assert set(matrix({"probe": case})) == set(ORDER)
    for symbol in ARITY.keys() | TUPLES.keys():
        assert symbol + "(" in study(n) + DISTRIBUTION


def test_strategy_extraction_and_mutations(tmp_path):
    frame = pine.datasets()["btc"].iloc[:160]
    case = exercise(SIGNAL_STUDY, frame, signal_reference(frame), tmp_path / "events")
    assert case["formula"]["status"] == "PASS"
    assert case["timing"]["status"] == "PASS"
    assert route_checks(frame, tmp_path)["signals"]["status"] == "PASS"
    results = mutations(frame)
    assert len(results) >= 17 and all(results.values())


def test_reference_windows_and_boundary_signals():
    frame = pine.datasets()["wave"]
    bars, expected = missing_case(frame)
    assert bars.close.iloc[2] == 3
    assert expected.sma.iloc[:3].isna().all()
    assert expected.sma.iloc[3] == pytest.approx(7 / 3)
    assert expected.wma.iloc[3] == 3
    assert expected.rsi.iloc[:7].isna().all() and expected.rsi.iloc[7] == 100
    assert pd.isna(expected.rma.iloc[5])
    edge = scalar(boundary_case(frame), 5)
    assert edge.crossover.iloc[3]
    assert edge.pivothigh.iloc[6] == 7
    assert edge.vwma.iloc[:6].isna().all()


def test_precision_signal_and_schema_guards():
    reference = pd.DataFrame(dict(value=[3.12349876, 2.0], buy=[0.0, 1.0]))
    new = reference.assign(value=[3.12345678, 2.0])
    assert compare(reference, new, initial=True)["status"] == "PASS"
    assert compare(reference, new, "regression", initial=True)["status"] == "FAIL"
    for broken in (
        new.assign(buy=[1e-12, 1.0]),
        new.assign(value=[np.nan, 2.0]),
        new[["buy", "value"]],
        new.drop(columns="buy"),
        new.set_axis([1, 2]),
    ):
        assert compare(reference, broken, initial=True)["status"] == "FAIL"


def test_overall_fails_closed():
    passed = {"status": "PASS"}
    record = dict(graph_equal=True, omitted=[], timing=passed, formula=passed)
    report = dict(
        checks={"test": record}, archive={}, mutations={"test": True}, routes={"signals": passed}
    )
    assert verdict(report) == "OPEN"
    report["archive"] = {"test": passed}
    assert verdict(report) == "PASS"
    assert verdict(dict(report, mutations={"test": False})) == "FAIL"
    assert verdict(dict(report, routes={"default": {"status": "FAIL"}})) == "FAIL"
    for key, bad in (
        ("omitted", ["alert"]),
        ("graph_equal", False),
        ("timing", {"status": "FAIL"}),
        ("formula", {"status": "FAIL"}),
    ):
        assert verdict(dict(report, checks={"bad": record | {key: bad}})) == "FAIL"


def test_external_decision_does_not_hide_unrelated_drift():
    metric = dict(
        status="FAIL",
        differences=1,
        first_difference=0,
        nan_differences=1,
        reference_first=0,
        actual_first=1,
    )
    raw = dict(status="FAIL", outputs={"strict_tr": metric})
    case = dict(
        graph_equal=True,
        omitted=[],
        timing=dict(status="PASS"),
        formula=dict(status="PASS", outputs={"strict_tr": {"status": "MATCH"}}),
        pinets=raw,
        diagnostics={"strict_tr": {"reproduced": True}},
    )
    report = dict(
        pinets="0.13.2",
        checks={"test": case},
        mutations={"a": True},
        routes={"default": {"status": "PASS"}},
        archive={"study": {"status": "PASS"}},
    )
    assert verdict(report) == "PASS"
    assert raw["status"] == "FAIL" and metric["decision"] == "PINETS_FIRST_RANGE"
    assert verdict(dict(report, pinets="unknown")) == "FAIL"
    metric["differences"] = 2
    assert verdict(report) == "FAIL"
    metric["differences"] = 1
    case["diagnostics"]["strict_tr"]["reproduced"] = False
    assert verdict(report) == "FAIL"


def test_reviewed_market5_population_deviation():
    from decimal import Decimal, localcontext
    from tools.local_pine.runtime import evaluate
    from tools.local_pine.slicing import candidate

    # 2026-09-12 08:00 UTC, incomplete four-hour export, row 363.
    prices = ["77286.01", "77225.7", "77268.09", "77269.55", "77356.04"]
    with localcontext() as ctx:
        ctx.prec = 42
        values = list(map(Decimal, prices))
        mean = sum(values) / 5
        independent = (sum((x - mean) ** 2 for x in values) / 5).sqrt()
    frame = pine.datasets()["wave"].iloc[:5].copy()
    frame["close"] = list(map(float, prices))
    actual = evaluate(
        frame, candidate('//@version=6\nindicator("SD")\nplot(ta.stdev(close, 5), "v")')
    )
    assert abs(actual.v.iloc[-1] - float(independent)) <= 1e-9
    reference = actual.v.copy()
    reference.iloc[-1] = 42.454521248903184
    from tools.local_pine.native import deviation_diagnostic

    diagnostic = deviation_diagnostic(frame.close, reference, 5)
    assert diagnostic["identical"] == 1 and diagnostic["maximum"] == 0
    assert diagnostic["nan_differences"] == 0
    assert pine.tv.compare(reference, actual.v, profile="external")["positions"] == [4]


def test_squeeze_diagnostic_does_not_excuse_late_or_regression_errors():
    from tools.local_pine.decisions import squeeze_exception

    flags = {k: {"status": "FAIL", "positions": [19]} for k in ("squeeze_off", "squeeze_neutral")}
    market = dict(
        timing={"status": "PASS"},
        diagnostic={"reproduced": True},
        regression={"squeeze_off": {"status": "MATCH"}},
        external=flags,
    )
    study = dict(mathematical="PASS", markets={"btc": market})
    assert squeeze_exception(study, "0.13.2")
    flags["squeeze_off"]["positions"] = [19, 20]
    assert not squeeze_exception(study, "0.13.2")
    flags["squeeze_off"]["positions"] = [19]
    market["regression"]["squeeze_off"]["status"] = "FAIL"
    assert not squeeze_exception(study, "0.13.2")


def test_boundary_extension_keeps_original_history_and_all_macd_outputs():
    frame = pine.datasets()["wave"]
    original = boundary_case(frame)
    extended = frame.iloc[:96].copy()
    extended.iloc[: len(original)] = original.to_numpy()
    expected = scalar(extended, 5)
    assert expected[["macd", "signal", "hist"]].count().tolist() == [71, 63, 63]
    pd.testing.assert_frame_equal(expected.iloc[:16], scalar(original, 5))


def test_active_wave_preserves_flat_control_and_exercises_held_state(tmp_path):
    from tools.local_pine.verification_cases import active_wave
    from tools.local_pine.decisions import formula_coverage

    original = pine.datasets()["wave"]
    active = active_wave(original)
    assert original.open.equals(original.close)
    pd.testing.assert_frame_equal(original.drop(columns="open"), active.drop(columns="open"))
    expected = signal_reference(active)
    assert expected.buy.sum() == 80 and expected.sell.sum() == 79
    assert expected.held.isna().sum() == 2
    assert expected.held.iloc[5] == active.close.iloc[2]
    checks = {
        name: exercise(SIGNAL_STUDY, bars, signal_reference(bars), tmp_path / name)
        for name, bars in (("wave-events", original), ("active-events", active))
    }
    coverage = formula_coverage(checks)
    assert coverage["status"] == "OPEN"  # Remaining studies are missing.
    assert len(coverage["covered_by"]) == 5
    checks["active-events"]["source_sha256"] = "unrelated"
    assert not formula_coverage(checks)["covered_by"]
    checks["wave-events"]["formula"]["outputs"]["held"]["nan_differences"] = 1
    assert formula_coverage(checks)["status"] == "FAIL"


@pytest.mark.parametrize("n", [5, 14])
def test_active_wave_both_directions(tmp_path, n):
    from tools.local_pine.verification_cases import active_wave

    frame = active_wave(pine.datasets()["wave"])
    expected = scalar(frame, n)[ORDER]
    assert expected.cross.sum() == 159
    assert expected.crossover.sum() == 80 and expected.crossunder.sum() == 79
    case = exercise(study(n), frame, expected, tmp_path / "active")
    assert case["formula"]["status"] == case["timing"]["status"] == "PASS"


def test_binary_transport_preserves_missing_and_last_bit():
    import hashlib
    import struct

    result = pd.DataFrame({"n": [1.0, -0.0, np.nan]})
    digest = hashlib.sha256(struct.pack(">BdBdBd", 1, 1.0, 1, 0.0, 0, 0.0)).hexdigest()
    pine.verify_transport(result, digest)
    for value, row in ((np.nextafter(1.0, 2.0), 0), (0.0, 2)):
        changed = result.copy()
        changed.iloc[row, 0] = value
        with pytest.raises(ValueError, match="binary64"):
            pine.verify_transport(changed, digest)
