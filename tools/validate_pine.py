"""Reproduce the reviewed Pine comparison locally. No account or network required."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
from time import perf_counter
import tracemalloc

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import validate_tradingview as tv
from tools.indicator_baselines import compare_baselines, deterministic_ohlcv
from tools.pine_catalog import PROJECT, REV
from tools.squeeze_reference import reference
from tools.validation_pilot import fixture

STUDY = PROJECT / "squeeze_momentum.json"
NUMERIC = PROJECT.parent / "pine-script-indicator-expansion/popular-tradingview-indicators"
VERSIONS = {"pinets": "0.13.2", "pynecore": "6.18.1"}


def datasets():
    history = pd.DataFrame(
        json.loads((tv.ROOT / "bamboo_ta/data/BTC_USDT-1d.json").read_text()),
        columns=["time", *tv.BARS],
    )
    history.index = pd.to_datetime(history.pop("time"), unit="ms", utc=True)
    test = deterministic_ohlcv()[tv.BARS].copy()
    test.index = test.index.tz_localize("UTC")
    # Alternating quiet and volatile periods expose both channel states.
    wave = fixture(n=320)
    wave.loc[wave.index[:100], "high"] += 12
    wave.loc[wave.index[:100], "low"] -= 12
    # Narrow individual bars with wide overnight gaps also exercise high-low mode.
    segment = wave.index[-60:]
    prices = np.tile([92.0, 108.0], 30)
    for field, delta in (("open", 0), ("close", 0), ("high", 1), ("low", -1)):
        wave.loc[segment, field] = prices + delta
    return {"synthetic": test, "wave": wave, "btc": history}


def payload(frame):
    index = frame.index
    if not isinstance(index, pd.DatetimeIndex) or index.tz is None or len(index) < 2:
        raise ValueError("Need at least two timezone-aware bars")
    times = index.as_unit("ms").asi8
    step = int(times[1] - times[0])
    if step <= 0 or step % 60000 or not np.all(np.diff(times) == step):
        raise ValueError("Expected complete, regular minute-based bars")
    values = frame[tv.BARS].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Non-finite market data")
    return dict(
        period="D" if step == 86400000 else str(step // 60000),
        rows=[[int(t), *v] for t, v in zip(times, values.tolist())],
    )


def archived(path, spec):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        row = db.execute(
            """SELECT source_code FROM script_versions
                            WHERE script_id=? AND version_id=?""",
            (spec["script_id"], spec["version_id"]),
        ).fetchone()
    if not row or hashlib.sha256(row[0].encode()).hexdigest() != spec["sha256"]:
        raise ValueError("Reviewed Pine source absent or changed")
    return row[0]


def decode(response, frame, request, engine, labels):
    if response["version"] != VERSIONS[engine]:
        raise ValueError(f"Unexpected {engine} version")
    rows = response["rows"]
    if [t for t, _ in rows] != [row[0] for row in request["rows"]]:
        raise ValueError("Reference timestamps changed")
    if any(set(values) != set(labels) for _, values in rows):
        raise ValueError("Unexpected or missing plots")
    result = pd.DataFrame([values for _, values in rows], index=frame.index, dtype=float)
    if np.isinf(result.to_numpy()).any():
        raise ValueError("Infinite output")
    return result


def verify_transport(result, expected):
    """Verify delivered plot bits independently of the engine's internal rounding."""
    digest = hashlib.sha256()
    for row in result.itertuples(index=False, name=None):
        for value in row:
            valid = not np.isnan(value)
            digest.update(struct.pack(">Bd", valid, value if valid and value else 0.0))
    if digest.hexdigest() != expected:
        raise ValueError("PineTS binary64 transport mismatch")
    result.attrs["binary64"] = expected


def execute(frame, engine, executable, labels, code=None, *, pilot=False, expansion=False):
    request = payload(frame)
    with tempfile.TemporaryDirectory() as work:
        if engine == "pinets":
            request["code"] = code
            command = ["node", "--max-old-space-size=512", PROJECT / "pinets.cjs", executable]
        else:
            study = "pyne_pilot.py" if pilot else "pyne_squeeze.py"
            if expansion == "002":
                study = "pyne_expansion_002.py"
            elif expansion:
                study = "pyne_expansion_001.py"
            shutil.copyfile(PROJECT / study, Path(work) / "study.py")
            command = [executable, "-I", PROJECT / "pyne_runner.py"]
        proc = subprocess.run(
            command,
            cwd=work,
            input=json.dumps(request, allow_nan=False),
            env={"PATH": os.environ["PATH"], "HOME": work, "TZ": "UTC"},
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
    packet = json.loads(proc.stdout)
    result = decode(packet, frame, request, engine, labels)
    if engine == "pinets":
        verify_transport(result, packet.get("binary64"))
    return result


def mapped(frame, spec):
    """Normalize sparse zero markers before checking exact event timing."""
    values = frame[list(spec["outputs"].values())].copy()
    values.columns = list(spec["outputs"])
    for key in spec.get("presence", []):
        values[key] = values[key].notna().astype(int)
    return values


def run_case(out, frame, spec, source, run, profile, *, cuts=None):
    if cuts is None:
        cuts = sorted({len(frame) // 2, len(frame) * 3 // 4, len(frame) - 1})
    source = dict(
        source,
        bars_sha256=hashlib.sha256(json.dumps(payload(frame)).encode()).hexdigest(),
        driver_sha256=tv.sha(Path(__file__)),
    )
    start = perf_counter()
    expected = run(frame)
    source["reference_seconds"] = perf_counter() - start
    normalized = mapped(expected, spec)
    source["reference_timing"] = tv.timing(
        lambda bars: mapped(run(bars), spec), frame, normalized, cuts, signals=spec["signals"]
    )
    report = tv.dossier(out, frame, spec, source, cuts, expected, profile=profile)
    if report["unmapped"]:
        raise ValueError(f"Unmapped Bamboo outputs: {report['unmapped']}")
    return report


def measure(frame, spec):
    """Descriptive local times, independent of validation verdicts."""
    tracemalloc.start()
    try:
        start = perf_counter()
        tv.calculate(spec["name"], frame, spec.get("params", {}))
        return dict(
            seconds=perf_counter() - start, traced_peak_bytes=tracemalloc.get_traced_memory()[1]
        )
    finally:
        tracemalloc.stop()


def verdict(report):
    metrics = report["outputs"].values()
    if (
        report["unmapped"]
        or report["timing"]["status"] != "PASS"
        or report["source"]["reference_timing"]["status"] != "PASS"
        or any(m["differences"] for m in metrics)
    ):
        return "FAIL"
    return "PASS" if metrics and all(m["status"] == "MATCH" for m in metrics) else "OPEN"


def startup_note(group, reports):
    """Describe only the pinned archive signature. Never override raw verdicts."""
    label, _, market = group.partition("-")
    report = reports[group]
    source = report["source"]
    if (
        label != "archive"
        or market not in {"synthetic", "wave", "btc"}
        or report["indicator"] != "squeeze_momentum"
        or source.get("provider") != "PineTS"
        or source.get("version") != "0.13.2"
        or source.get("sha256") != json.loads(STUDY.read_text())["sha256"]
        or report["unmapped"]
        or report["timing"]["status"] != "PASS"
        or source["reference_timing"]["status"] != "PASS"
    ):
        return ""
    expected = {"squeeze_neutral", "squeeze_off" if market == "btc" else "squeeze_on"}
    metrics = report["outputs"]
    if set(metrics) != {"sqzmom", "squeeze_on", "squeeze_off", "squeeze_neutral"}:
        return ""
    for key, row in metrics.items():
        if key in expected:
            if row["differences"] != 1 or row["positions"] != [19]:
                return ""
        elif row["differences"]:
            return ""
    for prefix in ("formula", "explicit", "pynecore"):
        control = reports.get(f"{prefix}-{market}")
        if (
            not control
            or set(control["outputs"]) != set(metrics)
            or control["rows"] != report["rows"]
            or verdict(control) == "FAIL"
            or (prefix == "formula" and verdict(control) != "PASS")
        ):
            return ""
    return (
        "Known PineTS 0.13.2 true-range seed pattern on candle 20. "
        "The archive uses the first high-low range. The explicit previous-close "
        "study agrees with Bamboo TA. Raw status and precision requirements still apply."
    )


def write_summary(root, reports, catalog):
    rows = []
    summaries = []
    for group, report in reports.items():
        state = verdict(report)
        diffs = sum(m["differences"] for m in report["outputs"].values())
        maximum = report["outputs"]["sqzmom"]["maximum"]
        reasons = sorted(
            {m["status"] for m in report["outputs"].values() if m["status"] != "MATCH"}
        )
        positions = sorted(
            {i for metric in report["outputs"].values() for i in metric["positions"]}
        )
        note = startup_note(group, reports)
        summaries.append(
            dict(
                group=group,
                startup_diagnostic=note,
                status=state,
                differences=diffs,
                max_error=maximum,
                rows=positions,
                reasons=reasons,
                performance=report["source"]["bamboo"],
            )
        )
        detail = ", ".join(reasons)
        if positions:
            detail += " · rows " + ", ".join(map(str, positions[:5]))
        if note:
            detail += " · " + note
        link = f"{group}/{report['indicator']}/report.html"
        rows.append(
            f'<tr><td><a href="{html.escape(link)}">{html.escape(group)}</a></td>'
            f"<td>{report['profile']}</td><td>{state} {html.escape(detail)}</td><td>{report['rows']}</td>"
            f"<td>{diffs}</td><td>{maximum}</td><td>{report['timing']['status']}</td>"
            f"<td>{report['source']['reference_timing']['status']}</td></tr>"
        )
    summary = dict(cases=summaries, catalog=catalog, tradingview="PENDING")
    tv.save_json(root / "summary.json", summary)
    page = """<!doctype html><meta charset="utf-8"><title>Bamboo TA · Pine validation</title>
<style>body{font:16px system-ui;margin:4%;color:#16344a}td,th{padding:.65rem;text-align:left;
border-bottom:1px solid #ccd}a{color:#006864}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>
<h1>Squeeze Momentum · Pine validation</h1>
<p>Native TradingView verification pending. Select a row to inspect plots and differences.
OPEN includes unconfirmed precision or missing transitions. FAIL includes timing errors.
Counts refer to output cells, including warm-up. No exclusions.</p>
<table><tr><th>Study and dataset</th><th>Profile</th><th>Result</th><th>Bars</th>
<th>Differences</th><th>Max momentum error</th><th>Bamboo timing</th><th>Reference timing</th></tr>"""
    page += "".join(rows) + "</table><h2>Independent catalog evidence</h2>"
    page += '<p><a href="https://github.com/PyneSys/pyne-in-the-wild">PyneSys · CC BY 4.0</a>. '
    page += "Catalog measurements do not certify Bamboo TA.</p><pre>"
    page += html.escape(json.dumps(catalog, indent=2)) + "</pre>"
    (root / "index.html").write_text(page, encoding="utf-8")
    return max({"PASS": 0, "OPEN": 1, "FAIL": 2}[item["status"]] for item in summaries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--hashes", type=Path, help="Require a pre-edit snapshot on both checks")
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument("--pyne-python", type=Path, default=tv.ROOT / ".pine-env/python/bin/python")
    parser.add_argument("--output", type=Path, default=PROJECT / "local/run")
    parser.add_argument(
        "--refresh-catalog",
        action="store_true",
        help="Rebuild the local index from pinned CSV files and archive",
    )
    parser.add_argument("--catalog", type=Path, default=PROJECT / "local/catalog.json")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        snapshot = args.hashes or Path(work) / "before.json"
        if args.hashes:
            compare_baselines(check_hashes=snapshot)
        else:
            compare_baselines(write_hashes=snapshot)
        reports, evidence = validate(args)
        counts = compare_baselines(check_hashes=snapshot)
        print("Regression and SHA-256 checks passed", counts)
        evidence["regression"] = dict(counts=counts, snapshot_sha256=tv.sha(snapshot))
        return write_summary(args.output, reports, evidence)


def validate(args):
    settings = json.loads(STUDY.read_text())
    pine = archived(args.archive, settings)
    config = json.loads((NUMERIC / "squeeze_momentum.json").read_text())
    study = NUMERIC / config["context"]["script_file"]
    if tv.sha(study) != config["context"]["script_sha256"]:
        raise ValueError("Numeric validation study changed")
    numeric = config["cases"][0]
    if args.refresh_catalog:
        from tools.pine_catalog import crosswalk, read_tables

        tables = list(read_tables(args.catalog.parent / "wild"))
        with sqlite3.connect(args.archive.resolve().as_uri() + "?mode=ro", uri=True) as db:
            catalog = crosswalk(db, tables)
        tv.save_json(args.catalog, catalog)
    else:
        catalog = json.loads(args.catalog.read_text())
    if REV not in catalog["credit"]:
        raise ValueError("Unexpected catalog revision")
    evidence = dict(
        credit=catalog["credit"],
        catalog_sha256=tv.sha(args.catalog),
        counts=catalog["counts"],
        matches=[
            m
            for m in catalog["matches"]
            if m["script"] == settings["script_id"] and m["local_hash"] == settings["sha256"]
        ],
    )
    base = dict(
        name=settings["name"],
        outputs={k: k for k in settings["outputs"]},
        signals=settings["signals"],
    )
    reports = {}
    for market, frame in datasets().items():

        def evaluate(label, spec, source, run, profile="external"):
            source["bamboo"] = measure(frame, spec)
            group = f"{label}-{market}"
            report = run_case(args.output / group / spec["name"], frame, spec, source, run, profile)
            reports[group] = report
            print(
                group,
                verdict(report),
                {k: m["differences"] for k, m in report["outputs"].items()},
                flush=True,
            )

        for label, params in [
            ("formula", {}),
            (
                "alternate",
                dict(bb_length=11, kc_length=7, bb_mult=1.1, kc_mult=1.2, use_true_range=False),
            ),
        ]:
            evaluate(
                label,
                dict(base, params=params, decimals=16),
                dict(
                    provider="Scalar least squares",
                    sha256=tv.sha(tv.ROOT / "tools/squeeze_reference.py"),
                ),
                lambda bars: reference(bars, **params),
                "mathematical",
            )
        for label, spec, code, digest in [
            ("archive", settings, pine, settings["sha256"]),
            ("explicit", numeric, study.read_text(), tv.sha(study)),
        ]:
            labels = list(spec["outputs"].values())
            if label == "explicit":
                labels.append("Volume")
            evaluate(
                label,
                spec,
                dict(
                    provider="PineTS",
                    version=VERSIONS["pinets"],
                    sha256=digest,
                    runner=tv.sha(PROJECT / "pinets.cjs"),
                ),
                lambda bars: execute(bars, "pinets", args.pinets.absolute(), labels, code),
            )
        evaluate(
            "pynecore",
            base,
            dict(
                provider="PyneCore manual port",
                version=VERSIONS["pynecore"],
                sha256=tv.sha(PROJECT / "pyne_squeeze.py"),
                runner=tv.sha(PROJECT / "pyne_runner.py"),
            ),
            lambda bars: execute(bars, "pynecore", args.pyne_python.absolute(), base["outputs"]),
        )
    return reports, evidence


if __name__ == "__main__":
    sys.exit(main())
