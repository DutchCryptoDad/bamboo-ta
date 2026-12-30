"""Local V4 ingestion and review gates. Fixtures never count as native evidence."""

import json
import os
from pathlib import Path

import pytest

from tools import validate_v4 as v4
from tools import v4_studies as studies

PREFIX = "bta_123456abcdef_"


@pytest.fixture
def pack(tmp_path):
    spec = dict(
        name="gap_size",
        id="gap_size",
        params={},
        decimals=12,
        new_indicator=True,
        outputs={k: k for k in v4.CASES["gap_size"]["outputs"]},
        signals=v4.CASES["gap_size"]["signals"],
    )
    config = dict(cases=[spec], context=dict(prefix=PREFIX))
    for name in ("exports", "reviews", "studies"):
        (tmp_path / name).mkdir()
    (tmp_path / "studies/test.json").write_text(json.dumps(config))
    bars = v4.pilot.market().iloc[:80]
    frame = bars.drop(columns="volume").copy()
    frame[PREFIX + "bta_volume"] = bars.volume
    frame[PREFIX + "bta_bar"] = range(len(frame))
    frame[PREFIX + "bta_precision"] = 1.234567891234
    oracle = v4.pilot.oracle.reference(bars, "gap_size")
    for label in oracle:
        frame["Chart: " + PREFIX + label] = oracle[label].astype(float)
    return tmp_path / "exports/arbitrary.CSV", {"test": config}, frame


def save(path, frame):
    frame.to_csv(path, index_label="time")


def test_csv_review_and_last_candle(pack, tmp_path):
    path, packs, frame = pack
    frame.iloc[-1, -1] = 100
    save(path, frame)
    _, frames = v4.read_batch(path, packs)
    assert len(frames["test"]) == 79
    assert v4.verify(tmp_path, packs) == 1
    summary = json.loads(next(tmp_path.glob("run-*/summary.json")).read_bytes())
    (row,) = summary["results"]
    assert row["status"] == "OPEN" and row["differences"] == 0
    assert "review pending" in row["issues"] and "V2/V3 evidence missing" in row["issues"]
    assert "PineTS finding requires explanation" in row["issues"]
    review = tmp_path / "reviews" / row["review"]
    review.write_text("{}")
    with pytest.raises(ValueError, match="Review"):
        v4.verify(tmp_path, packs)


@pytest.mark.parametrize("error", ["bar", "precision", "duplicate", "missing", "gap", "stale"])
def test_invalid_export(pack, error):
    path, packs, frame = pack
    if error == "bar":
        frame[PREFIX + "bta_bar"] += 1
    elif error == "precision":
        frame[PREFIX + "bta_precision"] = 1.23
    elif error == "duplicate":
        frame[PREFIX + "gap_value"] = 0
    elif error == "missing":
        frame = frame.iloc[:, :-1]
    elif error == "gap":
        frame = frame.drop(frame.index[12])
    else:
        frame.columns = [k.replace(PREFIX, "bta_bbbbbbbbbbbb_") for k in frame]
    save(path, frame)
    with pytest.raises(ValueError):
        v4.read_batch(path, packs)


def test_wrong_event_blocks_review(pack, tmp_path):
    path, packs, frame = pack
    frame.iloc[20, -1] += 0.000001
    save(path, frame)
    assert v4.verify(tmp_path, packs) == 2
    report = json.loads(next(tmp_path.glob("run-*/*/gap_size/manifest.json")).read_bytes())
    assert report["outputs"]["gap_down"]["positions"] == [20]
    assert report["outputs"]["gap_down"]["exact"]


def test_empty_inbox_is_open(pack, tmp_path):
    assert v4.verify(tmp_path, pack[1]) == 1


def test_source_and_output_coverage():
    assert set(studies.MAP) == set(v4.CASES)
    assert len(v4.CASES) == 25
    assert sum(len(c["outputs"]) for c in v4.CASES.values()) == 54
    for name, spec in v4.CASES.items():
        assert len(studies.MAP[name][2].split()) == len(spec["outputs"])
        assert set(spec["defaults"]) == set(spec["alternate"])


@pytest.mark.skipif(not os.environ.get("ARCHIVE"), reason="Local archive required")
def test_real_study_generation_and_tamper_detection(tmp_path):
    archive = Path(os.environ["ARCHIVE"])
    packs = v4.bundle(archive, tmp_path, True)
    assert len(packs) == 4
    hashes = json.loads((studies.PROJECT / "study_hashes.json").read_bytes())
    for name, config in packs.items():
        path = tmp_path / "studies" / (name + ".pine")
        assert hashes[path.name] == v4.tv.sha(path)
        script = path.read_text()
        assert "    plot(" not in script and "input(" not in script
        assert script.count("plot(") == 3 + sum(len(c["outputs"]) for c in config["cases"])
        for case in config["cases"]:
            for key in case["outputs"].values():
                assert script.count('title="' + config["context"]["prefix"] + key + '"') == 1
    assert "hidden_activity and not is_anomaly" in (tmp_path / "studies/volume.pine").read_text()
    path.write_text("changed")
    with pytest.raises(ValueError, match="differs"):
        v4.bundle(archive, tmp_path)


def test_four_decimal_export_and_signal_precision(pack):
    path, packs, frame = pack
    frame[PREFIX + "bta_precision"] = 1.2346
    save(path, frame)
    _, frames = v4.read_batch(path, packs)
    assert frames["test"].attrs["export_decimals"] == 4


def test_review_only_advances_matching_complete_evidence(pack, tmp_path, monkeypatch):
    path, packs, frame = pack
    save(path, frame)
    assert v4.verify(tmp_path, packs) == 1
    manifest = json.loads(next(tmp_path.glob("run-*/*/gap_size/manifest.json")).read_bytes())
    # Test doubles for the stage gate only. No test evidence leaves tmp_path.
    formula = dict(
        manifest,
        profile="mathematical",
        source=dict(provider="Independent formula", oracle="a" * 64),
    )
    formula["outputs"] = {
        k: dict(v, profile="mathematical") for k, v in manifest["outputs"].items()
    }
    for value in formula["outputs"].values():
        value["atol"], value["rtol"] = v4.tv.tolerance("mathematical", exact=value["exact"])
    engine = dict(
        manifest,
        source=dict(
            provider="PyneCore manual port",
            version="fixture",
            runner="a" * 64,
            sha256="b" * 64,
            reference_timing=manifest["timing"],
        ),
    )
    monkeypatch.setattr(v4, "prior", lambda *_: [formula, engine])
    review = next((tmp_path / "reviews").glob("*.json"))
    fields = json.loads(review.read_bytes())
    fields.update(
        parameters_verified=True,
        export_precision_verified=True,
        chart_source="fixture",
        version="test",
        history_and_seed="full",
        first_knowable_candle="2",
        timing_evidence="prefix",
        reviewer="fixture",
        date_utc="2026-01-01",
        unresolved=[],
    )
    v4.tv.save_json(review, fields)
    assert v4.verify(tmp_path, packs, tmp_path) == 1
    v4.tv.save_json(review, dict(fields, preflight_resolution="fixture exercised transitions"))
    assert v4.verify(tmp_path, packs, tmp_path) == 0
    frame.iloc[15, -1] += 1
    save(path, frame)
    assert v4.verify(tmp_path, packs, tmp_path) == 2


def test_supplement_needs_matching_reviewed_active_scope():
    active = dict(
        case="gap_size",
        result={"scope": "default"},
        status="PASS",
        level="V4",
        reviewed_inactive=False,
    )
    quiet = dict(active, status="OPEN", level="V3", reviewed_inactive=True)
    required = {"gap_size"}
    assert v4.combined_status([quiet], required)[0] == "OPEN"
    assert v4.combined_status([quiet, active], required) == ("PASS", ["gap_size"], [])
    assert v4.combined_status([active, dict(quiet, reviewed_inactive=False)], required)[0] == "OPEN"
    assert (
        v4.combined_status([active, dict(quiet, result={"scope": "other"})], required)[0] == "OPEN"
    )
    assert (
        v4.combined_status([active, dict(quiet, status="FAIL", reviewed_inactive=False)], required)[
            0
        ]
        == "FAIL"
    )
    assert v4.combined_status([active], required | {"gap_size_alt"})[0] == "OPEN"


def test_duplicate_supplement_cannot_supply_new_evidence(pack, tmp_path):
    path, packs, frame = pack
    save(path, frame)
    extra = tmp_path / "supplemental" / "gap_size"
    extra.mkdir(parents=True)
    (tmp_path / "studies/test.json").rename(tmp_path / "studies/volatility.json")
    save(extra / "copy.csv", frame)
    with pytest.raises(ValueError, match="Duplicate export"):
        v4.verify(tmp_path, {"volatility": packs["test"]})
