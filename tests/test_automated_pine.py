"""Offline gate tests. No external engines, private database or network needed."""

import hashlib
import json
import sqlite3

import pandas as pd
import pytest

from tools import validate_pine as pine
from tools.pine_catalog import crosswalk, read_tables


def database(path):
    with sqlite3.connect(path) as db:
        db.executescript("""
        CREATE TABLE scripts(id INTEGER, canonical_version INTEGER, kind TEXT);
        CREATE TABLE script_versions(script_id INTEGER, version_id INTEGER, tradingview_id TEXT, source_code TEXT);
        INSERT INTO scripts VALUES(1,11,'indicator'),(2,12,'indicator'),(3,13,'indicator'),(4,14,'indicator');
        INSERT INTO script_versions VALUES(1,11,NULL,'reviewed'),(2,12,'abcdefgh','changed'),
        (3,13,NULL,'// https://www.tradingview.com/script/abcdefgh-name/'),(4,14,NULL,'other');
        """)
    return hashlib.sha256(b"reviewed").hexdigest()


def test_catalog_is_evidence_only(tmp_path):
    path = tmp_path / "test.db"
    digest = database(path)
    entry = dict(
        id="PUB;12",
        sha256=digest,
        kind="indicator",
        tv_url="https://www.tradingview.com/script/abcdefgh/",
    )
    with sqlite3.connect(path) as db:
        result = crosswalk(db, [[entry], [], []])
    assert result["counts"] == dict(source_hash=1, id_only=1, citation_only=1, unlinked=1)
    assert all(not m["measurements"] for m in result["matches"])
    case = dict(script_id=1, version_id=11, sha256=digest)
    assert pine.archived(path, case) == "reviewed"
    for change in (dict(sha256="wrong"), dict(version_id=13), dict(script_id=3)):
        with pytest.raises(ValueError):
            pine.archived(path, case | change)
    (tmp_path / "corpus").mkdir()
    (tmp_path / "corpus/manifest.csv").write_text("tampered")
    with pytest.raises(ValueError):
        list(read_tables(tmp_path))


def test_datasets_and_sparse_events():
    for bars in pine.datasets().values():
        assert len(pine.payload(bars)["rows"]) == len(bars)
        with pytest.raises(ValueError):
            pine.payload(bars.drop(bars.index[1]))
    spec = json.loads(pine.STUDY.read_text())
    frame = pd.DataFrame({name: [None, 0.0, None] for name in spec["outputs"].values()})
    assert pine.mapped(frame, spec)["squeeze_on"].tolist() == [0, 1, 0]
    cfg = json.loads((pine.NUMERIC / "squeeze_momentum.json").read_text())
    assert (
        pine.tv.sha(pine.NUMERIC / cfg["context"]["script_file"]) == cfg["context"]["script_sha256"]
    )


def test_engine_protocol_rejects_bad_reference():
    bars = pine.fixture(n=3)
    data = pine.payload(bars)
    packet = dict(version=pine.VERSIONS["pinets"], rows=[[t, {"p": 0.0}] for t, *_ in data["rows"]])
    assert pine.decode(packet, bars, data, "pinets", ["p"]).index.equals(bars.index)
    for mutation in [dict(rows=packet["rows"][::-1]), dict(rows=[]), dict(version="unknown")]:
        with pytest.raises(ValueError):
            pine.decode(packet | mutation, bars, data, "pinets", ["p"])
    with pytest.raises(ValueError):
        pine.decode(packet, bars, data, "pinets", ["other"])


def test_timing_and_reports(tmp_path):
    frame = pine.datasets()["synthetic"].iloc[:200]
    config = json.loads(pine.STUDY.read_text())
    spec = dict(
        name=config["name"],
        signals=config["signals"],
        decimals=16,
        outputs={k: k for k in config["outputs"]},
    )

    def repaint(bars):
        result = pine.reference(bars)
        result.iloc[0, 0] = bars.close.iloc[-1]
        return result

    report = pine.run_case(
        tmp_path / "test" / spec["name"], frame, spec, dict(bamboo={}), repaint, "mathematical"
    )
    assert report["timing"]["status"] == "PASS"
    assert report["source"]["reference_timing"]["status"] == "FAIL"
    assert pine.write_summary(tmp_path, {"test": report}, {"credit": "<unsafe>"}) == 2
    assert "<unsafe>" not in (tmp_path / "index.html").read_text()
    report["source"]["reference_timing"]["status"] = "PASS"
    report["outputs"] = {"x": dict(status="PRECISION_UNKNOWN", differences=0)}
    assert pine.verdict(report) == "OPEN"
    report["outputs"]["x"]["status"] = "MATCH"
    assert pine.verdict(report) == "PASS"


def test_squeeze_seed_note_preserves_failure_and_requires_matching_controls():
    def case():
        return dict(
            indicator="squeeze_momentum",
            rows=320,
            unmapped=[],
            timing={"status": "PASS"},
            source=dict(
                provider="PineTS",
                version="0.13.2",
                reference_timing={"status": "PASS"},
                sha256=json.loads(pine.STUDY.read_text())["sha256"],
            ),
            outputs={
                k: dict(status="MATCH", differences=0, positions=[])
                for k in ("sqzmom", "squeeze_on", "squeeze_off", "squeeze_neutral")
            },
        )

    reports = {f"{k}-wave": case() for k in ("formula", "archive", "explicit", "pynecore")}
    replay = reports["archive-wave"]
    for key in ("squeeze_on", "squeeze_neutral"):
        replay["outputs"][key].update(status="FAIL", differences=1, positions=[19])
    assert "candle 20" in pine.startup_note("archive-wave", reports)
    assert pine.verdict(replay) == "FAIL"
    replay["outputs"]["squeeze_on"]["positions"] = [20]
    assert not pine.startup_note("archive-wave", reports)
    replay["outputs"]["squeeze_on"]["positions"] = [19]
    reports.pop("formula-wave")
    assert not pine.startup_note("archive-wave", reports)
