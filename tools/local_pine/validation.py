"""Profile-aware comparisons for reviewed archive sources only."""

import hashlib
import importlib.util
import json
import statistics
import time

from tools import validate_pine as pine
from tools.local_pine.archive import PROJECT
from tools.local_pine.diagnostics import squeeze_diagnostic
from tools.local_pine.slicing import candidate as compile_candidate
from tools.local_pine.runtime import evaluate
from tools.local_pine.references import CASES, wave


def benchmark(bars, source, plan):
    plain = compile_candidate(source, optimize=False, force="mode" in plan)
    before = evaluate(bars, plain)
    after = evaluate(bars, plan)
    if not before.equals(after):
        raise ValueError("Optimization changed output")
    times = {}
    for name, graph in (("original", plain), ("optimized", plan)):
        samples = []
        for _ in range(7):
            start = time.perf_counter()
            evaluate(bars, graph)
            samples.append(time.perf_counter() - start)
        times[name] = dict(nodes=len(graph["nodes"]), median_seconds=statistics.median(samples))
    return dict(rows=len(bars), repeats=7, timings=times)


def validate(directory, metadata, source, plan):
    if hashlib.sha256(source.encode()).hexdigest() != metadata["sha256"]:
        raise ValueError("Source changed during validation")
    squeeze = metadata["script_id"] == 56992
    sid = metadata["script_id"]
    if sid in CASES:
        vid, digest, reference = CASES[sid]
        labels = reference(pine.datasets()["wave"]).columns
        spec = dict(
            script_id=sid,
            version_id=vid,
            sha256=digest,
            signals=list(labels) if sid == 4118 else [],
            outputs={k: k for k in labels},
            scope="Mapped default values or conditions",
        )
    else:
        spec = json.loads((pine.STUDY if squeeze else PROJECT / "wave_trend.json").read_text())
        reference = pine.reference if squeeze else wave
    if (
        any(metadata[key] != spec[key] for key in ("script_id", "version_id", "sha256"))
        or not set(spec["outputs"].values()).issubset(plan["outputs"])
        or plan.get("mode") == "partial"
    ):
        # No unreviewed archive text is passed to a third-party engine.
        tests = {}
        for market, bars in pine.datasets().items():
            try:
                raw = evaluate(bars, plan)
                tests[market] = pine.tv.timing(
                    lambda frame: evaluate(frame, plan), bars, raw, [len(bars) // 2, len(bars) - 1]
                )
                tests[market]["empty"] = list(raw.columns[raw.isna().all()])
            except (ArithmeticError, ValueError, TypeError, KeyError) as error:
                tests[market] = dict(status="FAIL", reason=str(error))
        failed = any(t["status"] == "FAIL" for t in tests.values())
        return dict(
            status="FAIL" if failed else "OPEN",
            timing=tests,
            reason="No matching reviewed reference",
        )
    name = f"pine_{spec['script_id']}"
    module_spec = importlib.util.spec_from_file_location(name, directory / (name + ".py"))
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    candidate = getattr(module, name)

    def run(frame):
        return candidate(*(frame[key] for key in pine.tv.BARS))

    reports = {}
    status = "PASS" if squeeze else "OPEN"
    engine = pine.tv.ROOT / ".pine-env/node_modules/pinets"
    for market, bars in pine.datasets().items():
        raw = run(bars)
        if not raw.equals(evaluate(bars, plan)):
            raise ValueError("Code generation changed output")
        actual = pine.mapped(raw, spec)
        timing = pine.tv.timing(
            lambda frame: pine.mapped(run(frame), spec),
            bars,
            actual,
            [19, 20, 39, len(bars) // 2, len(bars) - 1],
            signals=spec["signals"],
        )
        if timing["status"] != "PASS":
            status = "FAIL"
        checks = {"mathematical": reference(bars)}
        if "name" in spec:
            checks["regression"] = pine.tv.calculate(spec["name"], bars, {})
        if squeeze and engine.is_dir():
            external = pine.execute(bars, "pinets", engine, list(spec["outputs"].values()), source)
            checks["external"] = pine.mapped(external, spec)
        elif status == "PASS":
            status = "OPEN"
        report = {"timing": timing, "rows": len(bars)}
        if squeeze and "external" in checks:
            report["diagnostic"] = squeeze_diagnostic(bars, checks["external"])
        for profile, expected in checks.items():
            report[profile] = {}
            for key in actual:
                result = pine.tv.compare(
                    expected[key],
                    actual[key],
                    profile=profile,
                    exact=key in spec["signals"],
                    new_indicator=sid in CASES,
                    decimals=None if profile == "external" else 16,
                )
                report[profile][key] = result
                if result["status"] == "FAIL":
                    status = "FAIL"
                elif result["status"] != "MATCH" and status == "PASS":
                    status = "OPEN"
        reports[market] = report
    math_status = {
        result["status"]
        for report in reports.values()
        for result in report["mathematical"].values()
    }
    return dict(
        status=status,
        markets=reports,
        unmapped_outputs=sorted(set(plan["outputs"]) - set(spec["outputs"].values())),
        mathematical="PASS"
        if math_status == {"MATCH"}
        else "FAIL"
        if "FAIL" in math_status
        else "OPEN",
        scope=spec.get("scope", "All four plots"),
        external="PineTS" if squeeze and engine.is_dir() else "missing",
    )
