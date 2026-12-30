"""Offline native TradingView evidence collection. Never submit Pine source."""

import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.local_pine.native import (
    CASES,
    FUNCTIONS,
    ROOT,
    EXTRAS,
    inventory,
    metrics,
    partial_market,
    pine,
    prepare,
    read_case,
    replay,
    source,
    tv,
)
from tools.local_pine.verification import emitted
from tools.local_pine.verification_cases import PREFIX

LOCAL = ROOT / "local"


def manifest():
    result = {}
    for case in CASES:
        path = ROOT / "pine" / f"{case}.pine"
        if path.read_text() != source(case):
            raise ValueError(f"Unreviewed source change: {case}")
        result[case] = tv.sha(path)
    return result


def store(db, path, case, symbol, interval, script_hash):
    """Keep immutable CSV snapshots by content, separate from each audit."""
    if not symbol.strip() or ":" not in symbol:
        raise ValueError("Supply the chart exchange and symbol")
    data = path.read_bytes()
    key = hashlib.sha256(data).hexdigest()
    with tempfile.TemporaryDirectory() as work:
        copy = Path(work) / "export.csv"
        copy.write_bytes(data)
        read_case(copy, case, interval)
    meta = (case, symbol, interval, script_hash)
    with db:
        db.execute("INSERT OR IGNORE INTO exports VALUES (?,?,?,?,?,?)", (key, *meta, data))
        if (
            db.execute(
                "SELECT study,symbol,interval,source FROM exports WHERE sha=?", (key,)
            ).fetchone()
            != meta
        ):
            raise ValueError("Conflicting provenance for this export")


def collect(db, hashes, companions=None):
    results = {}
    for key, case, symbol, interval, script_hash, data in db.execute(
        "SELECT * FROM exports ORDER BY sha"
    ):
        if hashlib.sha256(data).hexdigest() != key or script_hash != hashes[case]:
            raise ValueError("Stored source or export digest mismatch")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "export.csv"
            path.write_bytes(data)
            bars, reference, precision = read_case(path, case, interval)
        if companions is not None and case in EXTRAS and precision is not None:
            companions.setdefault(case.removesuffix("_extra"), {})[key] = bars
        result = replay(case, bars, reference, precision)
        result.update(
            case=case,
            symbol=symbol,
            interval=interval,
            first=str(bars.index[0]),
            last=str(bars.index[-1]),
            excluded_tail=bars.attrs["excluded_tail"],
            source_sha256=script_hash,
        )
        results[key] = result
    return results


def register(framework):
    """Preserve historical discrepancies separately from related tests on other bars."""
    report = json.loads(framework.read_text())
    findings = []
    for case, check in report["checks"].items():
        for key, value in check.get("pinets", {}).get("outputs", {}).items():
            if value["status"] != "FAIL":
                continue
            diagnosis = check.get("diagnostics", {}).get(key, {})
            target = (
                "gaps" if case == "missing" else "market14" if case.endswith("-14") else "market5"
            )
            findings.append(
                dict(
                    case=case,
                    output=key,
                    function=FUNCTIONS[key],
                    target=target,
                    reason=diagnosis.get("reason", "unknown"),
                    first=value["first_difference"],
                    rows=value["differences"],
                    reproduced=diagnosis.get("reproduced", False),
                    input_sha256=check["input_sha256"],
                    source_sha256=check["source_sha256"],
                    status="OPEN",
                )
            )
    return dict(sha256=tv.sha(framework), engine=report["pinets"], findings=findings)


def recheck(history, path):
    """Match the original PineTS comparisons by fixture identity, never by row number."""
    latest = json.loads(path.read_text())
    if not history["findings"] or not history["engine"] or latest["pinets"] != history["engine"]:
        raise ValueError("Missing comparisons or changed PineTS engine")
    history["recheck_sha256"] = tv.sha(path)
    for item in history["findings"]:
        case = latest["checks"][item["case"]]
        if case["input_sha256"] != item["input_sha256"]:
            if item["case"] != "boundary" or case.get("prefix_sha256") != item["input_sha256"]:
                raise ValueError("Fixture changed during historical replay")
            item["extended_rows"] = case["rows"]
        if item.get("source_sha256") and item["source_sha256"] != case["source_sha256"]:
            raise ValueError("Probe changed during historical replay")
        metric = case["pinets"]["outputs"][item["output"]]
        item["replay"] = metric["status"]
        item["remaining_rows"] = metric["differences"]


def exploratory(path):
    """Previous daily export with inferred parameters only. Never count as a suite run."""
    frame = tv.read_export(path, "1D").iloc[:-1]
    code = (
        PREFIX
        + """[m, s, h] = ta.macd(close, 12, 26, 9)
plot(m, "MACD")
plot(s, "Signal line")
plot(h, "Histogram")
plot(ta.ema(close, 9), "EMA")
plot(ta.rsi(close, 14), "RSI")
plot(ta.atr(14), "ATR")
"""
    )
    with tempfile.TemporaryDirectory() as work:
        _, run, _ = emitted(code, Path(work) / "daily")
        actual = run(frame[tv.BARS])
    return dict(
        status="OPEN",
        sha256=tv.sha(path),
        rows=len(frame),
        excluded_tail=1,
        reason="Inferred settings and unknown history and precision",
        outputs=metrics(frame[actual.columns], actual, None),
        after_500=metrics(frame[actual.columns].iloc[500:], actual.iloc[500:], None),
    )


def dashboard(report):
    parts = [
        '<!doctype html><meta charset="utf-8"><title>Native TradingView verification</title>',
        "<style>body{font:16px system-ui;margin:4% auto;max-width:1100px;color:#183147}"
        "td,th{padding:.45em;text-align:left;border-bottom:1px solid #ddd}table{width:100%}"
        "h1,h2{color:#006d71}</style><h1>Native TradingView verification</h1>",
        f"<p>{report['status']} · {len(report['exports'])} suite exports · closed bars only</p>",
        "<p>Local replays and inferred chart settings cannot establish native agreement.</p>",
    ]

    def table(title, header, rows):
        parts.append(
            f"<h2>{title}</h2><table><tr>" + "".join(f"<th>{x}</th>" for x in header) + "</tr>"
        )
        for row in rows:
            parts.append("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in row) + "</tr>")
        parts.append("</table>")

    table(
        "Function coverage",
        ["Function", "Probes", "Native evidence"],
        (
            (
                fn,
                ", ".join(v) or "Same context only, untested",
                ", ".join(report["evidence"].get(fn, [])) or "OPEN",
            )
            for fn, v in report["inventory"].items()
        ),
    )
    table(
        "Export details",
        ["Study", "Symbol", "Interval", "Output", "Decision", "First difference"],
        (
            (r["case"], r["symbol"], r["interval"], k, m["status"], m["compiler"].get("time", ""))
            for r in report["exports"].values()
            for k, m in r["outputs"].items()
        ),
    )
    if report.get("partial"):
        table(
            "Incomplete market exports · diagnostic only",
            ["Study", "Output", "Paired", "Missing mismatches", "Outside budget", "Maximum error"],
            (
                (
                    r["case"],
                    key,
                    m["compiler"]["compared"],
                    m["compiler"]["nan_differences"],
                    m["compiler"]["differences"],
                    m["compiler"]["maximum"],
                )
                for r in report["partial"]
                for key, m in r["outputs"].items()
            ),
        )
        table(
            "Standard deviation · second-moment diagnostic only",
            ["Study", "Paired", "Identical", "Max error", "Outside 1e-9"],
            (
                (r["case"], v["compared"], v["identical"], v["maximum"], v["differences"])
                for r in report["partial"]
                for v in [r["second_moment"]]
            ),
        )
        table(
            "Companion VWMA diagnostics only",
            ["Study", "Shared bars", "Identical OHLC", "Full windows", "Outside budget"],
            (
                (
                    r["case"],
                    v["shared"],
                    v["identical"],
                    v["windows"],
                    v.get("vwma", {}).get("differences"),
                )
                for r in report["partial"]
                for v in r.get("companions", {}).values()
            ),
        )
    table(
        "Historical PineTS discrepancies",
        [
            "Fixture",
            "Output",
            "First bar (0-based)",
            "Diagnostic",
            "PineTS replay",
            "Native fixture",
            "Related exports",
        ],
        (
            (
                f["case"],
                f["output"],
                f["first"],
                f["reason"],
                f.get("replay", "Not run"),
                f["status"],
                ", ".join(f["related"]),
            )
            for f in report.get("history", {}).get("findings", [])
        ),
    )
    table(
        "Local rehearsal",
        ["Study", "Rows", "Timing", "PineTS differences"],
        (
            (
                k,
                v["rows"],
                v["timing"]["status"],
                sum(m["differences"] > 0 for m in v["engine_comparison"].values())
                if "engine_comparison" in v
                else "Unavailable",
            )
            for k, v in report["local"].items()
        ),
    )
    if "daily" in report:
        table(
            "Exploratory daily export · settings unconfirmed",
            ["Output", "Paired", "Differences", "After 500 bars", "Status"],
            (
                (
                    k,
                    m["compared"],
                    m["differences"],
                    report["daily"]["after_500"][k]["differences"],
                    m["status"],
                )
                for k, m in report["daily"]["outputs"].items()
            ),
        )
    return "\n".join(parts)


def audit(args, hashes):
    report = dict(sources=hashes, inventory=inventory(), evidence={}, local={})
    companions = {}
    history = LOCAL / "historical.json"
    if args.framework:
        report["history"] = register(args.framework)
        if not history.exists():
            history.write_text(json.dumps(report["history"], indent=2))
    elif history.exists():
        report["history"] = json.loads(history.read_text())
    if args.recheck:
        if "history" not in report:
            raise ValueError("Supply the original --framework report first")
        recheck(report["history"], args.recheck)
    if args.daily:
        report["daily"] = exploratory(args.daily)
    with sqlite3.connect(LOCAL / "references.sqlite3") as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS exports (sha TEXT PRIMARY KEY, study TEXT, symbol TEXT,"
            "interval TEXT, source TEXT, data BLOB)"
        )
        for case, symbol, interval, path in args.ingest:
            if case not in CASES or interval not in ("1D", "4h"):
                raise ValueError("Unknown study or interval")
            store(db, Path(path), case, symbol, interval, hashes[case])
        report["exports"] = collect(db, hashes, companions)
    report["partial"] = [
        partial_market(Path(path), case, companions.get(case)) for case, path in args.market_prefix
    ]
    sample = pine.datasets()["btc"].iloc[:1000]
    for case in CASES:
        if case not in EXTRAS:
            report["local"][case] = replay(case, prepare(sample, case))
    for result in report["exports"].values():
        for key, metric in result["outputs"].items():
            report["evidence"].setdefault(FUNCTIONS[key], []).append(
                f"{result['case']}.{key} {metric['status']}"
            )
    for item in report.get("history", {}).get("findings", []):
        item["related"] = []
        for run in [*report["exports"].values(), *report["partial"]]:
            key = item["output"]
            target = run["case"].removesuffix("_extra")
            if key not in run["outputs"]:
                continue
            if target == item["target"] or (
                target == "synthetic"
                and (key in ("macd", "signal", "hist") or item["target"] == "market5")
            ):
                metric = run["outputs"][key]
                state = metric["status"]
                if "unverified" in run:
                    state = f"partial, {metric['compiler']['differences']} differences"
                item["related"].append(f"{run['case']} {state}")
    # A match for one chart never clears a historical discrepancy on a different input.
    failed = any(r["timing"]["status"] != "PASS" for r in report["local"].values())
    failed |= any(r["status"] == "FAIL" for r in report["exports"].values())
    required = set(CASES) - set(EXTRAS)
    matched = {r["case"] for r in report["exports"].values() if r["status"] == "MATCH"}
    report["pending"] = sorted(required - matched)
    report["status"] = (
        "FAIL"
        if failed
        else "OPEN"
        if report["pending"] or any(r["status"] == "OPEN" for r in report["exports"].values())
        else "SUPPORTED_CASES_MATCH"
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hashes", type=Path)
    parser.add_argument("--framework", type=Path)
    parser.add_argument("--recheck", type=Path, help="Current compiler verification report")
    parser.add_argument("--daily", type=Path)
    parser.add_argument(
        "--market-prefix", nargs=2, action="append", default=[], metavar=("CASE", "CSV")
    )
    parser.add_argument(
        "--ingest",
        nargs=4,
        action="append",
        default=[],
        metavar=("CASE", "EXCHANGE:SYMBOL", "INTERVAL", "CSV"),
    )
    args = parser.parse_args()
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    directory = Path(tempfile.mkdtemp(prefix="audit-", dir=LOCAL))
    print(directory, flush=True)
    with tempfile.TemporaryDirectory() as work:
        snapshot = args.hashes or Path(work) / "before.json"
        if args.hashes:
            pine.compare_baselines(check_hashes=snapshot)
        else:
            pine.compare_baselines(write_hashes=snapshot)
        try:
            report = audit(args, manifest())
        finally:
            baseline = pine.compare_baselines(check_hashes=snapshot)
        report.update(baseline=baseline, snapshot_sha256=tv.sha(snapshot))
    (directory / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    (directory / "index.html").write_text(dashboard(report))
    print(report["status"], "pending", report["pending"])
    return {"OPEN": 1, "FAIL": 2, "SUPPORTED_CASES_MATCH": 0}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
