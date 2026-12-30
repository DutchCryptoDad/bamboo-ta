"""Offline compiler. Archive sources are data, never Python programs."""

import argparse
import html
import json
import os
from pathlib import Path
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.validation_levels import conversion_level
from tools.local_pine.archive import LOCAL, describe, rows
from tools.local_pine.generate import generate
from tools.local_pine.parser import Blocked
from tools.local_pine.slicing import candidate
from tools.local_pine.survey import compare_trials, survey


EXCLUDED = frozenset(
    json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "projects/pine-script-indicator-expansion-007/excluded.json"
        ).read_text()
    )
)


def save(directory, filename, data):
    text = json.dumps(data, indent=2, allow_nan=False)
    (directory / (filename + ".json")).write_text(text)
    (directory / (filename + ".html")).write_text(
        '<!doctype html><meta charset="utf-8"><title>Offline Pine review</title>'
        "<h1>Local review only</h1><pre>" + html.escape(text) + "</pre>"
    )


def convert(args):
    if args.script_id in EXCLUDED:
        raise ValueError(f"Script {args.script_id} excluded from Bamboo TA import")
    record = next(rows(args.archive, args.script_id), None)
    if not record:
        raise ValueError("Canonical indicator not found")
    sid, vid, source, rights = record
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    directory = Path(tempfile.mkdtemp(prefix=f"{sid}-", dir=LOCAL))
    print(directory.relative_to(LOCAL.parent.parent.parent))
    metadata = dict(script_id=sid, version_id=vid, license=rights, **describe(source))
    report = dict(metadata=metadata, approval="manual review required")
    try:
        plan = candidate(source, force=getattr(args, "signals", False))
    except Blocked as error:
        save(directory, "conversion_report", dict(report, status="BLOCKED", reason=str(error)))
        print("BLOCKED", error)
        return 2
    generate(directory, sid, plan, metadata)
    report.update(
        mode=plan.get("mode", "direct"),
        omitted=plan.get("omitted", []),
        notes=plan.get("notes", []),
        kinds=plan.get("kinds", {}),
        source_lines=plan.get("source_lines", {}),
    )
    report.update(status="CANDIDATE", outputs=list(plan["outputs"]), inputs=plan["inputs"])
    result = {"status": "NOT_RUN"}
    if args.validate:
        from tools.local_pine.validation import validate

        result = validate(directory, metadata, source, plan)
        save(directory, "validation", result)
    if args.benchmark:
        from tools.local_pine.validation import benchmark
        from tools.validate_pine import datasets

        try:
            measurement = benchmark(datasets()["btc"], source, plan)
        except (ArithmeticError, ValueError, TypeError, KeyError) as error:
            measurement = dict(status="FAIL", reason=str(error))
            report["benchmark"] = "FAIL"
        save(directory, "benchmark", measurement)
    report["validation"] = result["status"]
    report["validation_level"] = conversion_level(plan, result)
    if args.report:
        report["plan"] = plan
    save(directory, "conversion_report", report)
    print(report["status"], result["status"], report["validation_level"])
    if report.get("benchmark") == "FAIL":
        return 2
    return {"FAIL": 2, "OPEN": 1}.get(result["status"], int(report["mode"] == "partial"))


def pilot(args):
    """Run each reviewed revision independently and keep failures visible."""
    from tools.local_pine.references import CASES

    outcomes = []
    for sid in (56992, 31225, *CASES):
        options = argparse.Namespace(
            archive=args.archive, script_id=sid, validate=True, benchmark=True, report=True
        )
        outcomes.append(convert(options))
    return max(outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("survey", "trial", "pilot", "replay-direct", "convert"):
        sub = commands.add_parser(command)
        sub.add_argument(
            "--archive", type=Path, default=os.getenv("ARCHIVE"), required=not os.getenv("ARCHIVE")
        )
        sub.add_argument("--hashes", type=Path)
        if command in ("trial", "survey"):
            sub.add_argument("--workers", type=int, choices=range(1, 9), default=1)
        if command == "replay-direct":
            sub.add_argument("--previous", type=Path, required=True)
        if command == "trial":
            sub.add_argument(
                "--previous", type=Path, help="Previous trial.jsonl from the same archive"
            )
    sub.add_argument(
        "--signals",
        action="store_true",
        help="Compatibility flag. Strategy extraction is now the default",
    )
    sub.add_argument("--script-id", type=int, required=True)
    sub.add_argument("--target", choices=["bamboo-ta"], default="bamboo-ta")
    for flag in ("validate", "benchmark", "report"):
        sub.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    if args.command == "convert" and args.script_id in EXCLUDED:
        parser.error(f"Script {args.script_id} excluded from Bamboo TA import")
    from tools.indicator_baselines import compare_baselines

    with tempfile.TemporaryDirectory() as work:
        snapshot = args.hashes or Path(work) / "before.json"
        if args.hashes:
            compare_baselines(check_hashes=snapshot)
        else:
            compare_baselines(write_hashes=snapshot)
        try:
            if args.command == "replay-direct":
                from tools.local_pine.survey import replay_direct

                report = replay_direct(args.archive, args.previous)
                LOCAL.mkdir(exist_ok=True, mode=0o700)
                save(LOCAL, "direct", report)
                print(report)
                return 2 if report["failed"] else int(bool(report["unavailable"]))
            if args.command == "pilot":
                return pilot(args)
            if args.command == "convert":
                return convert(args)
            if (
                args.command == "trial"
                and args.previous
                and args.previous.resolve() == (LOCAL / "trial.jsonl").resolve()
            ):
                raise ValueError("The previous report must be distinct from the output")
            counts = survey(args.archive, args.command == "trial", args.workers)
            if args.command == "trial" and args.previous:
                comparison = compare_trials(args.previous, LOCAL / "trial.jsonl")
                save(LOCAL, "comparison", comparison)
                if comparison["lost"]:
                    return 2
            return 2 if any(key.endswith("_difference") for key in counts) else 0
        finally:
            print("Baseline and SHA-256", compare_baselines(check_hashes=snapshot))


if __name__ == "__main__":
    sys.exit(main())
