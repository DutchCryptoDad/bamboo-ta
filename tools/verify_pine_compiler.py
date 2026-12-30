"""Offline compiler verification. Exit 2 on differences, 1 on missing evidence."""

import argparse
from collections import Counter
import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import validate_pine as pine
from tools.local_pine.archive import PROJECT, rows, describe
from tools.local_pine.generate import generate
from tools.local_pine.references import CASES
from tools.local_pine.slicing import candidate
from tools.local_pine.validation import validate
from tools.local_pine.decisions import adjudicate, formula_coverage
from tools.local_pine.verification import digest, compare, exercise, mutations, route_checks
from tools.local_pine.verification_cases import (
    ORDER,
    SIGNAL_STUDY,
    DISTRIBUTION,
    distribution_case,
    GAPS,
    bamboo,
    boundary_case,
    missing_case,
    scalar,
    signal_reference,
    study,
    active_wave,
)

ROOT = PROJECT.parent / "pine-compiler-verification-framework"
ENGINE = pine.tv.ROOT / ".pine-env/node_modules/pinets"


def archive_checks(path, output):
    results = {}
    if path is None:
        return results
    pins = {sid: (vid, digest) for sid, (vid, digest, _) in CASES.items()}
    for file in (pine.STUDY, PROJECT / "wave_trend.json"):
        spec = json.loads(file.read_text())
        pins[spec["script_id"]] = (spec["version_id"], spec["sha256"])
    for sid, pin in pins.items():
        row = next(rows(path, sid), None)
        if not row or (row[1], describe(row[2])["sha256"]) != pin:
            results[str(sid)] = dict(status="OPEN", reason="Missing or changed source")
            continue
        _, vid, source, _ = row
        metadata = dict(script_id=sid, version_id=vid, sha256=pin[1])
        directory = output / str(sid)
        directory.mkdir()
        plan = candidate(source)
        generate(directory, sid, plan, metadata)
        report = validate(directory, metadata, source, plan)
        report["source"] = metadata
        report["module_sha256"] = pine.tv.sha(directory / f"pine_{sid}.py")
        # Only unambiguous original plots. No outside symbols, requests or network providers.
        if sid in (119, 7063, 18305) and ENGINE.is_dir():
            from tools.local_pine.runtime import evaluate

            replay = {}
            for name, frame in pine.datasets().items():
                actual = evaluate(frame, plan)
                try:
                    # The pinned 119 source emits three graphical fills as extra plots.
                    # Require the complete known schema before selecting numeric outputs.
                    labels = list(actual) + (["fill", "#4", "#7"] if sid == 119 else [])
                    original = pine.execute(frame, "pinets", ENGINE, labels, source)
                except (ValueError, subprocess.SubprocessError) as error:
                    reason = type(error).__name__
                    if (
                        sid == 7063
                        and isinstance(error, subprocess.CalledProcessError)
                        and "Unsupported Pine Script version 4" in (error.stderr or "")
                    ):
                        reason = "PineTS 0.13.2 does not support this pinned v4 source"
                    replay[name] = dict(status="OPEN", reason=reason)
                    continue
                replay[name] = compare(original[list(actual)], actual, "external", initial=True)
                replay[name]["binary64"] = original.attrs.get("binary64")
                if replay[name]["status"] == "FAIL":
                    report["status"] = "FAIL"
            report["original_replay"] = replay
        results[str(sid)] = report
    return results


def probes(output):
    markets = pine.datasets()
    markets["active"] = active_wave(markets["wave"])
    checks = {}
    for key, frame in markets.items():
        for n in (5, 14):
            label = f"{key}-{n}"
            checks[label] = exercise(
                study(n),
                frame,
                scalar(frame, n)[ORDER],
                output / label,
                bamboo=bamboo(frame, n),
                engine=ENGINE,
                diagnostic_window=n,
            )
        checks[key + "-events"] = exercise(
            SIGNAL_STUDY, frame, signal_reference(frame), output / (key + "-events")
        )
    prefix = boundary_case(markets["wave"])
    edge = markets["wave"].iloc[:96].copy()
    edge.iloc[: len(prefix)] = prefix.to_numpy()
    checks["boundary"] = exercise(
        study(5),
        edge,
        scalar(edge, 5)[ORDER],
        output / "boundary",
        engine=ENGINE,
        diagnostic_window=5,
    )
    checks["boundary"]["prefix_sha256"] = digest(prefix)
    bars, expected = missing_case(markets["wave"])
    checks["missing"] = exercise(
        GAPS, bars, expected, output / "missing", engine=ENGINE, diagnostic_window=3
    )
    bars, expected = distribution_case(markets["wave"])
    checks["distribution"] = exercise(
        DISTRIBUTION, bars, expected, output / "distribution", engine=ENGINE
    )
    return checks


def matrix(checks):
    counts = {}
    for case in checks.values():
        for route in ("formula", "bamboo", "bamboo_legacy", "pinets"):
            for name, metric in case.get(route, {}).get("outputs", {}).items():
                state = metric["status"]
                label = (
                    "different"
                    if state == "FAIL"
                    else "matched"
                    if state == "MATCH"
                    else ("within budget" if state == "PRECISION_UNKNOWN" else "open")
                )
                counts.setdefault(name, {}).setdefault(route, Counter())[label] += 1
    return counts


def verdict(report):
    return adjudicate(report)


def dashboard(report):
    esc = html.escape
    parts = [
        '<!doctype html><meta charset="utf-8"><title>Pine compiler verification</title>',
        "<style>body{font:16px system-ui;color:#172939;max-width:1080px;margin:3rem auto}"
        "th,td{text-align:left;padding:.45rem;border-bottom:1px solid #ccd7db}"
        "table{width:100%;border-collapse:collapse}h2{color:#14756a}b{color:#ad3529}</style>",
        "<h1>Pine compiler verification</h1>",
        f"<p>Overall outcome <b>{esc(report['status'])}</b>. "
        "Generated modules checked against independent evidence. "
        "PineTS is a local third-party engine. Its precision is unconfirmed.</p>",
        '<p><a href="report.json">Detailed results, digests and first differences</a></p>',
        "<h2>Output checks</h2><table><tr><th>Output</th><th>Scalar</th>"
        "<th>Bamboo TA vs v6</th><th>Legacy seed</th><th>PineTS</th></tr>",
    ]
    coverage = report["formula_coverage"]
    parts.insert(
        -1,
        f"<h2>Independent formula coverage · {esc(coverage['status'])}</h2>"
        f"<p>{coverage['matches']} direct matches. Flat controls remain in the raw results.</p>"
        + "".join(
            f"<p>{esc(key)} covered by {esc(twin)}</p>"
            for key, twin in coverage["covered_by"].items()
        )
        + "<p>Binary64 digests verify PineTS plot transport only. Internal rounding remains separate.</p>",
    )
    parts.insert(
        -1,
        "<h2>Reviewed decisions</h2>"
        + "".join(
            f"<p>{esc(key)} · {value}</p>" for key, value in report.get("decisions", {}).items()
        )
        + "<p>The table retains raw differences. OPEN indicates incomplete evidence.</p>",
    )
    for key, row in sorted(report["matrix"].items()):
        parts.append(f"<tr><td>{esc(key)}</td>")
        for route in ("formula", "bamboo", "bamboo_legacy", "pinets"):
            text = ", ".join(f"{n} {state}" for state, n in row.get(route, {}).items())
            parts.append(
                "<td>"
                + (f"<b>{esc(text)}</b>" if "different" in text else esc(text) or "—")
                + "</td>"
            )
        parts.append("</tr>")
    parts.append("</table><h2>Case details</h2>")
    for key, case in report["checks"].items():
        parts.append(
            f'<h3><a href="{esc(key)}/probe.pine">{esc(key)}</a> · '
            f'<a href="{esc(key)}/pine_1.py">Python</a> · {case["timing"]["runs"]} timing runs</h3>'
        )
        for route in ("formula", "bamboo", "bamboo_legacy", "pinets"):
            if route not in case:
                continue
            failures = [
                esc(k + " " + v.get("decision", ""))
                for k, v in case[route].get("outputs", {}).items()
                if v["differences"]
            ]
            parts.append(
                f"<p>{route} {esc(case[route]['status'])} → {esc(case[route]['decision'])} {' '.join(failures)}</p>"
            )
    parts.append(
        "<h2>External differences by cause</h2>"
        "<p>Diagnostic alternatives only. Raw differences remain available in the JSON report.</p>"
    )
    causes = Counter(
        (item["reason"], item["reproduced"])
        for case in report["checks"].values()
        for item in case.get("diagnostics", {}).values()
    )
    for (reason, matched), count in sorted(causes.items()):
        state = "reproduced" if matched else "unresolved"
        parts.append(f"<p>{esc(reason)} · {count} {state}</p>")
    parts.append("<h2>Signal retention</h2>")
    for name, result in report["routes"].items():
        parts.append(
            f"<p>{esc(name)} · {result['status']} · missing {esc(str(result['missing']))}</p>"
        )
    parts.append("<h2>Archive studies</h2>")
    for key, r in report["archive"].items():
        parts.append(
            f"<p>{esc(key)} · formula {esc(r.get('mathematical', 'OPEN'))} · raw {esc(r['status'])} → {esc(r['decision'])} {esc(r.get('explanation', ''))}</p>"
        )
    parts.append("<h2>Fault detection</h2>")
    for name, detected in report["mutations"].items():
        parts.append(f"<p>{esc(name)} · {'detected' if detected else 'MISSED'}</p>")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", type=Path, help="Local SQLite archive for the eight reviewed revisions"
    )
    parser.add_argument("--hashes", type=Path)
    args = parser.parse_args()
    local = ROOT / "local"
    local.mkdir(mode=0o700, exist_ok=True)
    output = Path(tempfile.mkdtemp(dir=local, prefix="run-"))
    print(output, flush=True)
    with tempfile.TemporaryDirectory() as work:
        snapshot = args.hashes or Path(work) / "before.json"
        if args.hashes:
            pine.compare_baselines(check_hashes=snapshot)
        else:
            pine.compare_baselines(write_hashes=snapshot)
        try:
            checks = probes(output)
            btc = pine.datasets()["btc"]
            faults = mutations(btc)
            routes = route_checks(btc, output)
            archive = archive_checks(args.archive, output)
        finally:
            counts = pine.compare_baselines(check_hashes=snapshot)
            print("Baseline and SHA-256", counts)
        report = dict(
            checks=checks,
            mutations=faults,
            routes=routes,
            archive=archive,
            matrix=matrix(checks),
            baseline=counts,
            snapshot_sha256=pine.tv.sha(snapshot),
            pinets=pine.VERSIONS["pinets"] if ENGINE.is_dir() else None,
        )
        report["formula_coverage"] = formula_coverage(checks)
        report["status"] = verdict(report)
        coverage = report["formula_coverage"]["status"]
        if coverage == "FAIL" or report["status"] == "PASS" and coverage == "OPEN":
            report["status"] = coverage
        (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
        (output / "index.html").write_text(dashboard(report))
        print(report["status"], len(checks), "probes,", sum(faults.values()), "faults detected")
        return {"PASS": 0, "OPEN": 1, "FAIL": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
