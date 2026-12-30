"""Cumulative evidence for a single indicator implementation and parameter set."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.validation_profiles import tolerance

LEVELS = ("V0", "V1", "V2", "V3", "V4", "V5")
REQUIREMENTS = (
    "conversion",
    "technical checks",
    "independent formula",
    "independent engine",
    "reviewed TradingView export",
    "strategy replay",
)


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def valid_hash(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def bars_digest(bars):
    from tools.validate_tradingview import BARS

    return hashlib.sha256(bars[BARS].to_csv(float_format="%.17g", na_rep="NA").encode()).hexdigest()


def scope(report):
    spec = report["settings"]
    return digest(
        [
            report["indicator"],
            report["module_sha256"],
            report["baseline_manifest"],
            report["version"],
            report["validator_sha256"],
            report["implementation_sha256"],
            spec.get("params", {}),
            spec.get("inputs", {}),
            spec.get("new_indicator", False),
            sorted(report["outputs"]),
        ]
    )


def timed(check):
    cuts = check.get("cuts", [])
    return (
        check.get("status") == "PASS"
        and check.get("profile") == "regression"
        and bool(cuts)
        and all(type(c) is int and c > 0 for c in cuts)
        and check.get("runs") == 2 * len(cuts)
        and check.get("failures") == []
    )


def conversion_level(plan, result):
    """Report only technical and mapped formula evidence for generated candidates."""
    if (
        result["status"] in {"NOT_RUN", "FAIL"}
        or plan.get("mode") == "partial"
        or plan.get("omitted")
        or not plan.get("outputs")
    ):
        return "V0"
    markets = result.get("markets", {})
    checks = {k: v["timing"] for k, v in markets.items()} or result.get("timing", {})
    if set(checks) != {"synthetic", "wave", "btc"} or not all(
        timed(t) and not t.get("empty") for t in checks.values()
    ):
        return "V0"
    if (
        result.get("mathematical") == "PASS"
        and result.get("unmapped_outputs") == []
        and markets
        and all(
            len(m["mathematical"]) == len(plan["outputs"])
            and all(v["status"] == "MATCH" for v in m["mathematical"].values())
            for m in markets.values()
        )
    ):
        return "V2"
    return "V1"


def complete(report):
    profile, spec = report["profile"], report["settings"]
    signals = set(spec.get("signals", [])) | set(spec.get("presence", []))
    if (
        report.get("unmapped") != []
        or spec.get("start", 0) != 0
        or not report["outputs"]
        or set(report["outputs"]) != set(spec["outputs"])
        or not signals.issubset(report["outputs"])
    ):
        return False
    for name, m in report["outputs"].items():
        decimals = spec.get("decimals")
        if not m["exact"] and (
            type(decimals) is not int
            or not (4 if spec.get("new_indicator") else 9) <= decimals <= 16
        ):
            return False
        exact = m["exact"]
        if (
            type(exact) is not bool
            or (name in signals and not exact)
            or m["status"] != "MATCH"
            or m["compared"] <= 0
            or m["differences"]
            or m["nan_differences"]
            or m["positions"]
            or m["profile"] != profile
            or (m["atol"], m["rtol"]) != tolerance(profile, exact=exact)
            or (m.get("new_indicator") and not spec.get("new_indicator"))
        ):
            return False
    return True


def evidence_kind(report):
    """Only known, identified sources can establish independent confirmation."""
    source = report["source"]
    provider = source.get("provider")
    if not complete(report):
        return None
    if "reference_timing" in source and not timed(source["reference_timing"]):
        return None
    if (
        report["profile"] == "mathematical"
        and provider
        in {"Analytical wave · Bamboo conventions", "Scalar least squares", "Independent formula"}
        and valid_hash(source.get("oracle") or source.get("sha256"))
    ):
        return "V2"
    if report["profile"] != "external":
        return None
    if (
        provider in {"PineTS", "PyneCore manual port"}
        and source.get("version")
        and all(valid_hash(source.get(k)) for k in ("runner", "sha256"))
        and timed(source.get("reference_timing", {}))
    ):
        return "V3"
    if provider == "PineTS wave · archived floats" and all(
        valid_hash(source.get(k)) for k in ("data", "script", "reference")
    ):
        return "V3"
    if (
        provider == "TradingView CSV"
        and source.get("dropped_last") is True
        and all(valid_hash(source.get(k)) for k in ("csv_sha256", "config_sha256"))
    ):
        return "V4"
    return None


def reviewed(report, review):
    return (
        review.get("manifest_sha256") == report.get("_file_hash")
        and valid_hash(report.get("_file_hash"))
        and review.get("parameters_verified") is True
        and review.get("export_precision_verified") is True
        and review.get("unresolved") == []
        and all(
            isinstance(review.get(k), str) and review[k].strip()
            for k in (
                "chart_source",
                "version",
                "history_and_seed",
                "first_knowable_candle",
                "timing_evidence",
                "reviewer",
                "date_utc",
            )
        )
    )


def assess(reports, reviews=(), strategy=None):
    """Recompute every stage. Never trust a level stored in a submitted report."""
    if not reports or len({scope(r) for r in reports}) != 1:
        raise ValueError("Supply matching indicator, code, baseline, parameters and outputs")
    first = reports[0]
    evidence = {"V0"}
    failed = []
    technical = True
    for r in reports:
        if r["settings"]["name"] != r["indicator"] or not all(
            valid_hash(r.get(k))
            for k in (
                "module_sha256",
                "baseline_manifest",
                "input_sha256",
                "validator_sha256",
                "implementation_sha256",
            )
        ):
            raise ValueError("Incomplete indicator identity")
        timing = r["timing"]
        ref = r["source"].get("reference_timing", {})
        if (
            timing["status"] == "FAIL"
            or ref.get("status") == "FAIL"
            or any(
                m["status"] == "FAIL" or m["differences"] or m["nan_differences"]
                for m in r["outputs"].values()
            )
        ):
            failed.append(r["source"].get("provider", r["profile"]))
        technical &= timed(timing) and max(timing["cuts"]) < r["rows"] and bool(r["outputs"])
        kind = evidence_kind(r)
        if kind == "V4" and not any(reviewed(r, review) for review in reviews):
            continue
        if kind:
            evidence.add(kind)
    if technical:
        evidence.add("V1")
    if strategy is not None:
        if strategy["scope"] != scope(first):
            raise ValueError("Strategy scope differs from the indicator")
        if (
            strategy["status"] == "FAIL"
            or strategy["timing"]["status"] == "FAIL"
            or "FAIL" in strategy["outputs"].values()
        ):
            failed.append("strategy")
        elif (
            strategy["status"] == "PASS"
            and timed(strategy["timing"])
            and all(
                valid_hash(strategy.get(k))
                for k in ("strategy_sha256", "reference_sha256", "input_sha256")
            )
            and max(strategy["timing"]["cuts"]) < strategy["rows"]
            and all(strategy["outputs"].get(k) == "MATCH" for k in ("entry", "exit", "position"))
            and any(
                r["input_sha256"] == strategy["input_sha256"]
                and r["rows"] == strategy["rows"]
                and evidence_kind(r) == "V4"
                and any(reviewed(r, rev) for rev in reviews)
                for r in reports
            )
        ):
            evidence.add("V5")
    if failed:
        evidence = {"V0"}
    missing = [k for k in LEVELS if k not in evidence]
    rank = LEVELS.index(missing[0]) - 1 if missing else 5
    return dict(
        indicator=first["indicator"],
        scope=scope(first),
        level=LEVELS[rank],
        status="FAIL" if failed else "PASS" if rank else "OPEN",
        failed=failed,
        evidence=sorted(evidence),
        missing={k: REQUIREMENTS[LEVELS.index(k)] for k in missing},
        minimum_for_inclusion=rank >= 2,
        production_candidate=rank == 5,
    )


def strategy_evidence(manifest, bars, reference, run, strategy_sha256, reference_sha256, cuts):
    """Run a trusted local strategy callable. Never import code from an evidence document."""
    from tools.validate_tradingview import BARS, compare, timing

    if not valid_hash(strategy_sha256) or not valid_hash(reference_sha256):
        raise ValueError("Identify the strategy and independent reference")
    bars = bars[BARS].copy()
    if (
        bars_digest(bars) != manifest["input_sha256"]
        or not bars.index.equals(reference.index)
        or not bars.index.is_unique
        or not bars.index.is_monotonic_increasing
    ):
        raise ValueError("Strategy input or timestamp mismatch")
    columns = ["entry", "exit", "position"]
    actual = run(bars.copy())
    if list(reference) != columns or list(actual) != columns or not actual.index.equals(bars.index):
        raise ValueError("Expected aligned entry, exit and position columns")
    if reference.isna().any().any() or not reference[columns[:2]].isin([0, 1]).all().all():
        raise ValueError("Expected complete strategy events and positions")
    checks = timing(run, bars, actual, cuts, signals=columns)
    outputs = {key: compare(reference[key], actual[key], exact=True)["status"] for key in columns}
    states = set(outputs.values())
    passed = states == {"MATCH"} and timed(checks)
    return dict(
        scope=scope(manifest),
        input_sha256=bars_digest(bars),
        rows=len(bars),
        strategy_sha256=strategy_sha256,
        reference_sha256=reference_sha256,
        timing=checks,
        outputs=outputs,
        status="FAIL"
        if "FAIL" in states or checks["status"] == "FAIL"
        else "PASS"
        if passed
        else "OPEN",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifests", nargs="+", type=Path)
    parser.add_argument("--review", action="append", default=[], type=Path)
    parser.add_argument("--strategy", type=Path)
    parser.add_argument("--require", choices=LEVELS, default="V2")
    args = parser.parse_args()
    from tools import validate_tradingview as tv

    try:
        reports = []
        for path in args.manifests:
            data = path.read_bytes()
            reports.append(dict(json.loads(data), _file_hash=hashlib.sha256(data).hexdigest()))
        current = tv.implementation_hash()
        if any(
            r["implementation_sha256"] != current
            or r["validator_sha256"] != tv.sha(Path(tv.__file__))
            or r["baseline_manifest"] != tv.sha(tv.MANIFEST)
            for r in reports
        ):
            raise ValueError("Stale evidence. Regenerate manifests with this checkout")
        result = assess(
            reports,
            [json.loads(p.read_bytes()) for p in args.review],
            json.loads(args.strategy.read_bytes()) if args.strategy else None,
        )
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.error(str(exc))
    result["required"] = args.require
    if not result["failed"]:
        result["status"] = "PASS" if result["level"] >= args.require else "OPEN"
    print(json.dumps(result, indent=2))
    return {"PASS": 0, "OPEN": 1, "FAIL": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
