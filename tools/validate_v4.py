"""Generate and review local TradingView exports for Expansion 002."""

import argparse
import csv
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import validate_tradingview as tv
from tools import validation_levels as levels
from tools import validate_expansion_002 as pilot
from tools.v4_studies import PROJECT, CASES, studies


def bundle(archive, root, generate=False):
    """Regenerate from pinned revisions on verification. Never trust edited mappings."""
    packs = {}
    files = {}
    hashes = json.loads((PROJECT / "study_hashes.json").read_bytes())
    for category, code, config in studies(archive):
        if config["context"]["script_sha256"] != hashes[category + ".pine"]:
            raise ValueError(
                f"{category}: review generated study and preflight findings before use"
            )
        packs[category] = config
        files[category + ".pine"] = code
        files[category + ".json"] = json.dumps(config, indent=2) + "\n"
    if generate:
        for directory in ("studies", "exports", "reviews"):
            (root / directory).mkdir(exist_ok=True, parents=True)
    for name, content in files.items():
        path = root / "studies" / name
        if not path.exists() and generate:
            path.write_bytes(content.encode())
        if path.read_bytes() != content.encode():
            raise ValueError(
                f"{name} differs from the reviewed build. Use a fresh --work directory."
            )
    return packs


def read_batch(path, packs, interval=None):
    """Identify scripts by versioned plot titles, independently of CSV name or order."""
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    labels = {}
    for i, label in enumerate(header):
        label = label.strip()
        key = label.lower()
        match = re.search(r"bta_[0-9a-f]{12}_\w+$", label)
        if match:
            key = match[0]
        elif key not in ("time", "open", "high", "low", "close"):
            continue
        if key in labels:
            raise ValueError(f"Duplicate CSV column: {key}")
        labels[key] = i
    expected = set()
    selected = []
    for category, config in packs.items():
        prefix = config["context"]["prefix"]
        if not any(k.startswith(prefix) for k in labels):
            continue
        columns = ["bta_volume", "bta_bar", "bta_precision"]
        columns.extend(label for case in config["cases"] for label in case["outputs"].values())
        expected.update(prefix + name for name in columns)
        selected.append((category, prefix, columns))
    seen = {k for k in labels if k.startswith("bta_")}
    if not selected or expected != seen:
        raise ValueError(
            f"{path.name}: unknown, incomplete or stale plot set {sorted(expected ^ seen)}"
        )
    rows = list(reader)
    if len(rows) < 4 or any(len(row) != len(header) for row in rows):
        raise ValueError("Too few rows or inconsistent CSV width")
    frames = {}
    for category, prefix, columns in selected:
        # The study exports actual volume even if the chart has no Volume pane.
        names = ["time", "open", "high", "low", "close"]
        positions = [labels[k] for k in names] + [labels[prefix + k] for k in columns]
        with tempfile.TemporaryDirectory() as work:
            clean = Path(work) / "bars.csv"
            with clean.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(names + ["volume"] + columns[1:])
                writer.writerows([row[i] for i in positions] for row in rows)
            frame = tv.read_export(clean, interval)
        if not frame.bta_bar.eq(list(range(len(frame)))).all():
            raise ValueError("Incomplete history: export from bar_index 0 without gaps")
        # Determine a conservative precision bound from the exported control.
        # The reviewer must still check individual series and chart settings.
        probe = Decimal("1.234567891234")
        digits = next(
            (
                n
                for n in range(4, 13)
                for rounding in (ROUND_DOWN, ROUND_HALF_UP)
                if frame.bta_precision.eq(
                    float(probe.quantize(Decimal(1).scaleb(-n), rounding=rounding))
                ).all()
            ),
            None,
        )
        if digits is None:
            raise ValueError("Export precision control failed. Check study and export settings.")
        frames[category] = frame.iloc[:-1].copy()
        frames[category].attrs["export_decimals"] = digits
    return digest, frames


def prior(evidence, spec):
    if evidence is None:
        return []
    reports = []
    for market in ("wave", "btc"):
        for role in ("formula", "engine"):
            path = evidence / market / spec["id"] / role / "manifest.json"
            record = json.loads(path.read_bytes())
            source = record["source"]
            if (
                source["archive_sha256"] != CASES[spec["name"]]["sha256"]
                or source["pilot_sha256"] != tv.sha(Path(pilot.__file__))
                or source["driver_sha256"] != tv.sha(Path(pilot.pine.__file__))
                or record["settings"]["signals"] != spec["signals"]
            ):
                raise ValueError(f"Stale evidence: {path}")
            if role == "formula":
                if source["oracle"] != tv.sha(Path(pilot.oracle.__file__)):
                    raise ValueError("Stale formula")
            elif (
                source["sha256"] != tv.sha(pilot.STUDY)
                or source["runner"] != tv.sha(pilot.pine.PROJECT / "pyne_runner.py")
                or source["version"] != pilot.pine.VERSIONS["pynecore"]
            ):
                raise ValueError("Stale engine study")
            reports.append(record)
    return reports


def evaluate(root, folder, batch, spec, frame, csv_hash, config, evidence):
    key = spec["id"]
    spec = dict(spec, decimals=frame.attrs["export_decimals"])
    source = dict(
        provider="TradingView CSV",
        csv_sha256=csv_hash,
        config_sha256=tv.sha(root / "studies" / (batch + ".json")),
        dropped_last=True,
        context=config["context"],
        archive_sha256=CASES[spec["name"]]["sha256"],
        importer_sha256=tv.sha(Path(__file__)),
    )
    findings = json.loads((PROJECT / "preflight_findings.json").read_bytes()).get(key, [])
    source["preflight_findings"] = findings
    report = tv.dossier(folder, frame, spec, source, profile="external")
    token = tv.sha(folder / "manifest.json")
    report["_file_hash"] = token
    review_path = root / "reviews" / f"{key}-{token}.json"
    if not review_path.exists():
        review = json.loads((tv.PROJECT / "review-template.json").read_bytes())
        review.update(case=key, manifest_sha256=token, unresolved=findings, preflight_resolution="")
        tv.save_json(review_path, review)
    review = json.loads(review_path.read_bytes())
    if review.get("case") != key or review.get("manifest_sha256") != token:
        raise ValueError(f"Review does not match {key}")
    resolved = not findings or bool(str(review.get("preflight_resolution") or "").strip())
    outcome = levels.assess(prior(evidence, spec) + [report], [review] if resolved else [])
    metrics = report["outputs"]
    issues = [
        f"{k}: {m['status']} {m['first_difference'] or ''}"
        for k, m in metrics.items()
        if m["status"] != "MATCH"
    ]
    if not levels.reviewed(report, review):
        issues.append("review pending")
    if not resolved:
        issues.append("PineTS finding requires explanation")
    if evidence is None:
        issues.append("V2/V3 evidence missing")
    if not levels.timed(report["timing"]):
        issues.append("timing incomplete")
    status = "FAIL" if outcome["failed"] else "PASS" if outcome["level"] == "V4" else "OPEN"
    # A quiet market remains OPEN on its own. Only an independently reviewed
    # active dataset of identical scope can supply missing event transitions.
    inactive = (
        levels.reviewed(report, review)
        and resolved
        and outcome["level"] == "V3"
        and not report["unmapped"]
        and levels.timed(report["timing"])
        and {m["status"] for m in metrics.values()} <= {"MATCH", "NO_TRANSITION"}
        and any(m["status"] == "NO_TRANSITION" for m in metrics.values())
        and all(
            m["status"] == "MATCH" or (m["exact"] and m["compared"] > 0) for m in metrics.values()
        )
    )
    return dict(
        case=key,
        status=status,
        level=outcome["level"],
        issues=issues,
        reviewed_inactive=inactive,
        source_csv=csv_hash,
        review=review_path.name,
        comparisons=sum(m["compared"] for m in metrics.values()),
        differences=sum(m["differences"] for m in metrics.values()),
        prefix_matches=sum(m.get("accepted_by_prefix", 0) for m in metrics.values()),
        result=outcome,
    )


def combined_status(results, required):
    """Count configurations, keeping every submitted dataset and failure visible."""
    passed = {
        (row["case"], row["result"]["scope"])
        for row in results
        if row["status"] == "PASS" and row["level"] == "V4"
    }
    missing = sorted(required - {row["case"] for row in results})
    blocked = {
        row["case"]
        for row in results
        if (row["case"], row["result"]["scope"]) not in passed
        or (row["status"] != "PASS" and not row["reviewed_inactive"])
    }
    approved = sorted(required - set(missing) - blocked)
    failed = any(row["status"] == "FAIL" for row in results)
    status = "FAIL" if failed else "PASS" if required and len(approved) == len(required) else "OPEN"
    return status, approved, missing


def verify(root, packs, evidence=None, interval=None):
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    print(folder)
    results, links, seen = [], [], set()
    # Declare the single requested study before comparing a supplemental CSV.
    # The full set of plots and controls must still be present in the file.
    supplement = root / "supplemental" / "gap_size"
    paths = sorted((root / "exports").iterdir())
    if supplement.is_dir():
        paths.extend(sorted(supplement.iterdir()))
    for path in paths:
        if path.suffix.lower() != ".csv":
            continue
        digest, frames = read_batch(path, packs, interval)
        if path.parent == supplement and set(frames) != {"volatility"}:
            raise ValueError("Expected the complete volatility study for Gap Size")
        for category, frame in frames.items():
            config = packs[category]
            for spec in config["cases"]:
                key = spec["id"]
                if path.parent == supplement and key != "gap_size":
                    continue
                if (digest, key) in seen:
                    raise ValueError("Duplicate export")
                seen.add((digest, key))
                target = folder / digest / key
                row = evaluate(root, target, category, spec, frame, digest, config, evidence)
                results.append(row)
                links.append(
                    f'<li><a href="{digest}/{key}/report.html">{key}</a> [{digest[:12]}] '
                    f"{row['status']} {row['level']} {html.escape(', '.join(row['issues']))} "
                    f'<a href="{digest}/{key}/differences.csv">CSV</a> '
                    f'<a href="../reviews/{row["review"]}">Review</a></li>'
                )
    required = {case["id"] for config in packs.values() for case in config["cases"]}
    status, approved, missing = combined_status(results, required)
    tv.save_json(
        folder / "summary.json",
        dict(status=status, approved=approved, missing=missing, results=results),
    )
    page = (
        f'<!doctype html><meta charset="utf-8"><title>Expansion 002</title>'
        f"<h1>TradingView V4 · {status} ({len(approved)}/{len(required)} configurations)</h1>"
        "<p>OPEN rows with no transitions remain visible when another reviewed market "
        "confirms the same configuration. Each link shows one dataset.</p>"
        f"<p>Missing configurations: {', '.join(missing)}</p>"
        "<p>Linked reports display individual comparisons. Cumulative levels appear here.</p>"
        "<ul>" + "".join(links) + "</ul>"
    )
    (folder / "index.html").write_text(page, encoding="utf-8")
    print(status, len(results), "reports,", len(missing), "missing configurations")
    return {"PASS": 0, "OPEN": 1, "FAIL": 2}[status]


def preflight(root, packs):
    """Run the exact generated studies in local PineTS. Never issue native credit."""
    folder = Path(tempfile.mkdtemp(prefix="pinets-", dir=root))
    print(folder, flush=True)
    pine = pilot.pine
    results = {}
    for market, bars in (("wave", pilot.market()), ("btc", pine.datasets()["btc"])):
        for category, config in packs.items():
            code = (root / "studies" / (category + ".pine")).read_text(encoding="utf-8")
            labels = re.findall(r'title="(bta_\w+)"', code)
            prefix = config["context"]["prefix"]
            cache = {}

            def replay(data):
                token = levels.bars_digest(data)
                if token not in cache:
                    plots = pine.execute(
                        data, "pinets", tv.ROOT / ".pine-env/node_modules/pinets", labels, code
                    )
                    plots.columns = [label.removeprefix(prefix) for label in plots]
                    if (
                        not plots.bta_precision.eq(1.234567891234).all()
                        or not plots.bta_bar.eq(list(range(len(data)))).all()
                        or not plots.bta_volume.eq(data.volume).all()
                    ):
                        raise ValueError("PineTS control mismatch")
                    cache[token] = plots
                return cache[token]

            for spec in config["cases"]:
                try:
                    source = dict(
                        provider="PineTS preflight",
                        version=pine.VERSIONS["pinets"],
                        sha256=config["context"]["script_sha256"],
                        runner=tv.sha(pine.PROJECT / "pinets.cjs"),
                    )
                    report = pine.run_case(
                        folder / market / spec["id"], bars, spec, source, replay, "external"
                    )
                except subprocess.CalledProcessError as exc:
                    raise ValueError(f"{category}: {exc.stderr[:300]}") from exc
                verdict = pine.verdict(report)
                results[market + "/" + spec["id"]] = verdict
                if verdict != "PASS":
                    print(market, spec["id"], verdict, flush=True)
    tv.dashboard(folder)
    tv.save_json(folder / "summary.json", results)
    return 2 if "FAIL" in results.values() else int("OPEN" in results.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", choices=["expansion-002"], default="expansion-002")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--generate", action="store_true")
    action.add_argument("--preflight", action="store_true")
    action.add_argument("--verify", action="store_true")
    parser.add_argument("--work", type=Path, default=PROJECT / "local")
    parser.add_argument("--archive", type=Path, default=os.environ.get("ARCHIVE"))
    parser.add_argument("--evidence", type=Path, help="Expansion 002 V3 review directory")
    parser.add_argument("--interval", help="Expected continuous candle interval, e.g. 4h")
    args = parser.parse_args()
    if not args.archive:
        parser.error("Set ARCHIVE or pass --archive")
    try:
        packs = bundle(args.archive, args.work, args.generate)
        if args.generate:
            print("Generated", len(packs), "studies in", args.work / "studies")
            return 0
        if args.preflight:
            return preflight(args.work, packs)
        evidence = args.evidence
        if evidence is None:
            runs = (pilot.PROJECT / "local").glob("review-*/levels.json")
            latest = max(runs, key=lambda path: path.stat().st_mtime_ns, default=None)
            if latest:
                evidence = latest.parent
        print("Prior evidence:", evidence or "not supplied")
        return verify(args.work, packs, evidence, args.interval)
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        sqlite3.Error,
        csv.Error,
        AttributeError,
    ) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
