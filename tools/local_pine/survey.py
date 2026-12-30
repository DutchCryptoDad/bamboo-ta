"""Static archive census and optional bounded numerical trials."""

import json
from collections import Counter

from .archive import LOCAL, POPULAR, rows, describe
from contextlib import ExitStack
from functools import lru_cache
from multiprocessing import get_context
from .parser import Blocked
from .slicing import candidate


def _inspect(record):
    sid, vid, source, rights, trial = record
    source = source or ""
    item = dict(id=sid, revision=vid, license=rights, **describe(source))
    try:
        plan = candidate(source)
    except Blocked as error:
        return dict(item, status="blocked", reason=str(error))
    mode = plan.get("mode", "direct")
    item.update(
        status="compiled",
        operations=len(plan["nodes"]),
        mode=mode,
        notes=plan.get("notes", []),
        omitted=len(plan.get("omitted", [])),
        kinds=dict(Counter(plan.get("kinds", {}).values())),
    )
    calls = Counter(op for op, _, _ in plan["nodes"])
    if trial:
        try:
            item.update(_test_plan(sid, source, plan))
        except (ArithmeticError, ValueError, TypeError, KeyError) as error:
            item.update(status="runtime_blocked", reason=str(error)[:120])
    item["_calls"] = calls
    return item


@lru_cache(maxsize=1)
def _fixtures():
    from tools.validate_pine import datasets

    result = []
    for key, frame in datasets().items():
        cut = len(frame) // 2
        changed = frame.copy()
        changed.iloc[cut:, :4] *= 1.75
        changed.iloc[cut:, 4] *= 3
        result.append((key, frame, cut, changed))
    return result


def _test_plan(sid, source, plan):
    from .generate import render
    from .runtime import evaluate

    render(sid, plan)
    plain = candidate(source, optimize=False)
    problems = []
    for market, sample, cut, changed in _fixtures():
        result = evaluate(sample, plan)
        if not result.equals(evaluate(sample, plain)):
            return dict(status="optimization_difference", market=market)
        if not result.iloc[:cut].equals(evaluate(sample.iloc[:cut], plan)):
            return dict(status="prefix_difference", market=market)
        if not result.iloc[:cut].equals(evaluate(changed, plan).iloc[:cut]):
            return dict(status="future_difference", market=market)
        if result.isna().all().any():
            problems.append((market, "empty_plot"))
        if "mode" in plan and not any(
            plan["nodes"][idx][0] not in ("field", "literal")
            and result[key].nunique(dropna=False) > 1
            for key, idx in plan["outputs"].items()
        ):
            problems.append((market, "no_dynamic_calculation"))
    if problems:
        return dict(status=problems[0][1], issues=problems)
    return dict(status="partial" if plan.get("mode") == "partial" else "consistent")


def survey(path, trial=False, workers=1):
    LOCAL.mkdir(exist_ok=True, mode=0o700)
    counts, classes, features, versions, calls, modes = (Counter() for _ in range(6))
    popular = {}
    name = "trial" if trial else "survey"
    jobs = ((*row, trial) for row in rows(path))
    with ExitStack() as stack:
        if workers > 1:
            pool = stack.enter_context(get_context("spawn").Pool(workers))
            records = pool.imap(_inspect, jobs, chunksize=12)
        else:
            records = map(_inspect, jobs)
        temp = LOCAL / (name + ".jsonl.tmp")
        stream = stack.enter_context(temp.open("w"))
        for index, item in enumerate(records, 1):
            classes[item["category"]] += 1
            features.update(item["flags"])
            versions[item["version"]] += 1
            calls.update(item.pop("_calls", {}))
            counts[item["status"]] += 1
            if "mode" in item:
                modes[item["mode"] + " / " + item["status"]] += 1
            if item["id"] in POPULAR:
                popular[item["id"]] = item
            print(json.dumps(item), file=stream)
            if index % 5000 == 0:
                print(index, counts, flush=True)
    temp.replace(LOCAL / (name + ".jsonl"))
    summary = dict(
        total=sum(counts.values()),
        status=counts,
        classes=classes,
        features=features,
        versions=versions,
        operations=calls,
        modes=modes,
        popular=[popular.get(s, {"status": "missing"}) for s in POPULAR],
    )
    if trial:
        summary["review"] = review_queue(LOCAL)
    (LOCAL / (name + ".json")).write_text(json.dumps(summary, indent=2))
    (LOCAL / (name + ".html")).write_text(dashboard(summary))
    print(summary["total"], counts, modes)
    return counts


def dashboard(summary):
    """Render only aggregates and escaped diagnostics. No remote resources."""
    from html import escape

    parts = [
        '<!doctype html><meta charset="utf-8"><title>Local Pine review</title>',
        "<style>body{font:16px system-ui;max-width:920px;margin:3rem auto;color:#183346}"
        "td,th{padding:.45rem 1rem;border-bottom:1px solid #ccc;text-align:left}"
        "table{border-collapse:collapse;width:100%}h2{color:#176857}</style>",
        "<h1>Pine compiler correctness and reliability</h1>",
        f"<p>{summary['total']:,} canonical indicators. Internal checks only. "
        "Independent numerical evidence is required before promotion.</p>",
    ]
    if "review" in summary:
        parts.append(
            '<p><a href="review.csv">Download the local review queue</a>. '
            "Check unresolved drawings and dynamic alerts before using signals.</p>"
        )
    for section in ("status", "review", "modes", "classes", "features", "versions"):
        if section not in summary:
            continue
        parts.append(f"<h2>{section.title()}</h2><table>")
        for key, count in sorted(summary[section].items()):
            parts.append(f"<tr><td>{escape(key)}</td><td>{count:,}</td></tr>")
        parts.append("</table>")
    parts.append(
        "<h2>Popular sample</h2><table><tr><th>Rank</th><th>Local ID</th>"
        "<th>Outcome</th><th>First diagnostic</th></tr>"
    )
    for rank, record in enumerate(summary["popular"], 1):
        parts.append(
            f"<tr><td>{rank}</td><td>{record.get('id', '—')}</td>"
            f"<td>{escape(record['status'])}</td>"
            f"<td>{escape(record.get('reason', ''))}</td></tr>"
        )
    return "\n".join(parts + ["</table>"])


def compare_trials(before, after):
    """Compare only identical source revisions and record any lost candidates."""
    from itertools import zip_longest

    counts = Counter()
    lost = []
    with before.open() as old, after.open() as new:
        for a, b in zip_longest(old, new):
            if a is None or b is None:
                raise ValueError("Different archive sizes")
            left, right = json.loads(a), json.loads(b)
            if any(left[k] != right[k] for k in ("id", "revision", "sha256")):
                raise ValueError("Archive identities differ")
            start, end = left["status"], right["status"]
            counts[f"{start} to {end}"] += 1
            if (start != "blocked" and end == "blocked") or (
                start == "consistent" and end != start
            ):
                lost.append(right["id"])
    return dict(transitions=counts, lost=lost, total=sum(counts.values()))


def review_queue(root):
    """Separate unresolved event sources from clean extraction candidates."""
    import csv

    counts = Counter()
    with (
        (root / "trial.jsonl").open() as stream,
        (root / "review.csv").open("w", newline="") as output,
    ):
        writer = csv.writer(output)
        writer.writerow(
            [
                "script_id",
                "revision",
                "sha256",
                "review",
                "values",
                "markers",
                "alerts",
                "color_conditions",
                "bars",
                "omitted",
                "presentation_removed",
            ]
        )
        for line in stream:
            item = json.loads(line)
            if item.get("mode") not in ("extracted", "partial") or item["status"] not in (
                "consistent",
                "partial",
            ):
                continue
            group = "candidate"
            if item["mode"] == "partial":
                group = "partial"
            elif "unmapped drawing or dynamic event" in item["notes"]:
                group = "check_events"
            counts[group] += 1
            writer.writerow(
                [
                    item["id"],
                    item["revision"],
                    item["sha256"],
                    group,
                    *(
                        item["kinds"].get(k, 0)
                        for k in ("value", "marker", "alert", "color", "bars")
                    ),
                    item["omitted"],
                    any(n.startswith("presentation") for n in item["notes"]),
                ]
            )
    return counts


def replay_direct(path, previous):
    """Compare v3 direct outputs with extraction on a shared runtime and wave bars."""
    from tools.validate_pine import datasets
    from .parser import compile_source
    from .runtime import evaluate

    expected = {}
    with previous.open() as stream:
        for record in map(json.loads, stream):
            if record.get("mode") == "direct":
                if record["id"] in expected:
                    raise ValueError("Duplicate direct script ID")
                expected[record["id"]] = record
    if not expected:
        raise ValueError("No direct records in previous trial")
    frame = datasets()["wave"]
    report = dict(total=len(expected), identical=0, expanded=0, unavailable=[], failed=[])
    for sid, revision, source, _ in rows(path):
        old = expected.pop(sid, None)
        if old is None:
            continue
        if revision != old["revision"] or describe(source)["sha256"] != old["sha256"]:
            raise ValueError(f"Original revision required for {sid}")
        try:
            direct = evaluate(frame, compile_source(source))
        except (Blocked, ArithmeticError, ValueError, TypeError, KeyError):
            key = "unavailable" if old["status"] == "runtime_blocked" else "failed"
            report[key].append(sid)
            continue
        try:
            current = evaluate(frame, candidate(source))
            same = direct.equals(current[direct.columns])
        except (Blocked, ArithmeticError, ValueError, TypeError, KeyError):
            same = False
        if same:
            report["identical"] += 1
            report["expanded"] += int(len(current.columns) > len(direct.columns))
        else:
            report["failed"].append(sid)
    if expected:
        raise ValueError("Missing original direct scripts")
    return report
