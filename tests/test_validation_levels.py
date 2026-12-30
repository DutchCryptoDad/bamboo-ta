"""Cumulative evidence, scope separation and exact strategy contracts."""

import json
import sys

import pandas as pd
import pytest

from tools import validate_tradingview as tv
from tools import validation_levels as levels
from tools.validation_pilot import fixture, oracle

HASH = "a" * 64


def trade(bars):
    position = (bars.close > 100).astype(int)
    delta = position.diff().fillna(position)
    return pd.DataFrame(dict(entry=delta > 0, exit=delta < 0, position=position))


@pytest.fixture
def bundle(tmp_path):
    bars = fixture()
    spec = dict(
        name="simple_moving_average", params={"length": 10}, outputs={"sma": "sma"}, decimals=12
    )
    timing = dict(status="PASS", profile="regression", cuts=[50], runs=2, failures=[])
    sources = [
        dict(provider="Independent formula", oracle=HASH),
        dict(provider="PineTS", version="test", sha256=HASH, runner=HASH, reference_timing=timing),
        dict(provider="TradingView CSV", csv_sha256=HASH, config_sha256=HASH, dropped_last=True),
    ]
    reports = []
    for i, source in enumerate(sources):
        path = tmp_path / str(i)
        r = tv.dossier(
            path,
            bars,
            spec,
            source,
            reference=oracle(bars),
            profile="external" if i else "mathematical",
        )
        r["_file_hash"] = tv.sha(path / "manifest.json")
        reports.append(r)
    review = dict(
        manifest_sha256=reports[-1]["_file_hash"],
        unresolved=[],
        parameters_verified=True,
        export_precision_verified=True,
        chart_source="fixture",
        version="test",
        history_and_seed="full",
        first_knowable_candle="10",
        timing_evidence="prefix",
        reviewer="test",
        date_utc="2026-01-01",
    )
    strategy = levels.strategy_evidence(
        reports[-1], bars, trade(bars), trade, HASH, HASH, [50, 100]
    )
    return reports, review, strategy


def test_cumulative_and_order_independent(bundle):
    reports, review, strategy = bundle
    analytical, engine, native = reports
    assert analytical["validation"]["level"] == "V2"
    assert levels.assess([engine])["level"] == "V1"
    assert levels.assess([analytical, native], [review], strategy)["level"] == "V2"
    assert levels.assess(reports)["level"] == "V3"
    assert levels.assess(reports, [review])["level"] == "V4"
    approved = levels.assess(reports[::-1], [review], strategy)
    assert approved["level"] == "V5" and approved["production_candidate"]
    analytical["timing"]["runs"] = 0
    assert levels.assess(reports, [review], strategy)["level"] == "V0"


@pytest.mark.parametrize("field", ["module_sha256", "implementation_sha256", "baseline_manifest"])
def test_mixed_versions_rejected(bundle, field):
    reports, _, _ = bundle
    reports[1][field] = HASH
    with pytest.raises(ValueError):
        levels.assess(reports)


def test_partial_or_failed_cannot_promote(bundle):
    reports, review, strategy = bundle
    for change in ({"unmapped": ["untested"]}, {"source": {"provider": "unidentified"}}):
        assert levels.assess([reports[0] | change])["level"] == "V1"
    assert levels.assess(reports, [review | {"unresolved": ["gap"]}])["level"] == "V3"
    assert levels.assess(reports, [review | {"manifest_sha256": HASH}])["level"] == "V3"
    reports[1]["outputs"]["sma"]["status"] = "PRECISION_UNKNOWN"
    assert levels.assess(reports, [review], strategy)["level"] == "V2"
    reports[1]["outputs"]["sma"]["status"] = "FAIL"
    result = levels.assess(reports, [review], strategy)
    assert result["status"] == "FAIL" and not result["minimum_for_inclusion"]


def test_strategy_timing_exactness_and_scope(bundle):
    reports, review, strategy = bundle
    bars = fixture()
    ref = trade(bars)
    ref["position"] = ref.position.astype(float)
    ref.iloc[55, 2] += 1e-12
    bad = levels.strategy_evidence(reports[-1], bars, ref, trade, HASH, HASH, [50])
    assert levels.assess(reports, [review], bad)["status"] == "FAIL"

    def leak(data):
        return trade(data).astype(int).shift(-1, fill_value=0)

    bad = levels.strategy_evidence(reports[-1], bars, leak(bars), leak, HASH, HASH, [50, 100])
    assert bad["timing"]["status"] == "FAIL"
    with pytest.raises(ValueError):
        levels.strategy_evidence(reports[-1], bars, ref.shift(freq="1h"), trade, HASH, HASH, [50])
    assert levels.assess(reports, [review], strategy | {"input_sha256": HASH})["level"] == "V4"
    with pytest.raises(ValueError):
        levels.assess(reports, [review], strategy | {"scope": HASH})


def test_cli_rechecks_review_hash(tmp_path, bundle, monkeypatch, capsys):
    _, review, strategy = bundle
    for name, obj in (("review", review), ("strategy", strategy)):
        (tmp_path / name).write_text(json.dumps(obj))
    paths = [str(tmp_path / str(i) / "manifest.json") for i in range(3)]
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "levels",
            *paths,
            "--require",
            "V5",
            "--review",
            str(tmp_path / "review"),
            "--strategy",
            str(tmp_path / "strategy"),
        ],
    )
    assert levels.main() == 0
    assert json.loads(capsys.readouterr().out)["level"] == "V5"
    with open(paths[-1], "a") as out:
        out.write(" ")
    assert levels.main() == 1
    insufficient = json.loads(capsys.readouterr().out)
    assert insufficient["level"] == "V3" and insufficient["required"] == "V5"
    assert insufficient["status"] == "OPEN"


def test_conversion_requires_full_technical_and_formula_coverage():
    plan = {"outputs": ["price"]}
    timing = dict(status="PASS", profile="regression", cuts=[10], runs=2, failures=[])
    check = dict(timing=timing, mathematical={"price": {"status": "MATCH"}})
    result = dict(
        status="OPEN",
        mathematical="PASS",
        unmapped_outputs=[],
        markets=dict.fromkeys(["synthetic", "wave", "btc"], check),
    )
    assert levels.conversion_level(plan, {"status": "NOT_RUN"}) == "V0"
    assert levels.conversion_level(plan, result) == "V2"
    assert levels.conversion_level(plan, result | {"unmapped_outputs": ["other"]}) == "V1"
    assert levels.conversion_level(plan | {"mode": "partial"}, result) == "V0"
    assert levels.conversion_level(plan, result | {"status": "FAIL"}) == "V0"


def test_invalid_precision_missing_transitions_and_unbound_evidence(bundle):
    reports, review, strategy = bundle
    reports[1]["settings"] = reports[1]["settings"] | {"decimals": 2}
    assert levels.assess(reports, [review], strategy)["level"] == "V2"
    reports[1]["settings"]["decimals"] = 12
    reports[0]["outputs"]["sma"]["status"] = "NO_TRANSITION"
    assert levels.assess(reports, [review], strategy)["level"] == "V1"
    reports[1]["settings"]["params"] = {"length": 11}
    with pytest.raises(ValueError):
        levels.assess(reports)
    with pytest.raises(ValueError):
        levels.assess([])
