"""Independent checks for emitted modules. No user-specified Python is imported."""

import hashlib
import importlib.util
import tempfile
import subprocess
from pathlib import Path

import pandas as pd

from tools import validate_pine as pine
from .generate import generate
from .diagnostics import diagnose
from .runtime import evaluate
from .slicing import candidate
from .verification_cases import EVENTS, PREFIX, ROUTES, SIGNAL_STUDY


def digest(frame):
    return hashlib.sha256(frame.to_csv(float_format="%.17g", na_rep="NA").encode()).hexdigest()


def emitted(source, directory, *, force=True):
    """Only call with repository-owned fixtures or their predefined mutations."""
    directory.mkdir()
    plan = candidate(source, force=force)
    generate(directory, 1, plan, {"sha256": hashlib.sha256(source.encode()).hexdigest()})
    path = directory / "pine_1.py"
    spec = importlib.util.spec_from_file_location("pine_1", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def run(frame):
        return module.pine_1(*(frame[key] for key in pine.tv.BARS))

    return plan, run, pine.tv.sha(path)


def compare(expected, actual, profile="mathematical", *, initial=False):
    """Missing or reordered outputs must never disappear through intersection."""
    if not expected.index.equals(actual.index):
        return {"status": "FAIL", "reason": "index"}
    if not expected.columns.equals(actual.columns) or not actual.columns.is_unique:
        return {
            "status": "FAIL",
            "reason": "schema",
            "expected": list(expected),
            "actual": list(actual),
        }
    results = {}
    for key in expected:
        # External precision is unknown. Numerical agreement cannot certify it.
        metric = pine.tv.compare(
            expected[key],
            actual[key],
            profile=profile,
            exact=key in EVENTS,
            new_indicator=initial,
            decimals=None if profile == "external" else 16,
        )
        positions = metric.pop("positions")
        metric["first_difference"] = positions[0] if positions else None
        if positions:
            pos = positions[0]
            metric["timestamp"] = str(actual.index[pos])
            metric["expected"] = str(expected[key].iloc[pos])
            metric["actual"] = str(actual[key].iloc[pos])
        results[key] = metric
    statuses = {m["status"] for m in results.values()}
    status = "FAIL" if "FAIL" in statuses else "PASS" if statuses == {"MATCH"} else "OPEN"
    return dict(status=status, outputs=results)


def exercise(
    source,
    frame,
    expected,
    directory,
    *,
    bamboo=None,
    engine=None,
    initial=False,
    diagnostic_window=None,
):
    """Run generated Python, both graph variants and independent comparisons."""
    before = frame.copy(deep=True)
    plan, run, module_hash = emitted(source, directory)
    (directory / "probe.pine").write_text(source)
    actual = run(frame)
    if not frame.equals(before):
        raise AssertionError("Candidate modified its input")
    graphs = [evaluate(frame, graph) for graph in (plan, candidate(source, False, force=True))]
    timing = pine.tv.timing(
        run, frame, actual, sorted({1, 3, 5, 14, len(frame) // 2, len(frame) - 1}), signals=EVENTS
    )
    result = dict(
        rows=len(frame),
        input_sha256=digest(frame),
        output_sha256=digest(actual),
        module_sha256=module_hash,
        source_sha256=pine.tv.sha(directory / "probe.pine"),
        mode=plan["mode"],
        timing=timing,
        omitted=plan["omitted"],
        graph_equal=all(actual.equals(graph) for graph in graphs),
        formula=compare(expected, actual, initial=initial),
    )
    if bamboo is not None:
        shared = actual.filter(items=bamboo.columns)
        result["bamboo"] = compare(bamboo, shared, "regression")
        # Report first-price vs mean-seeded differences on the v6 route.
        # A separate legacy result never replaces the v6 measurements.
        seeded = [key for key in ("ema", "macd", "signal", "hist") if key in shared]
        if seeded and plan["version"] == 6:
            legacy = candidate(source.replace("//@version=6", "//@version=5", 1))
            result["bamboo_legacy"] = compare(
                bamboo[seeded], evaluate(frame, legacy)[seeded], "regression"
            )
    if engine is not None:
        if engine.is_dir():
            try:
                external = pine.execute(frame, "pinets", engine, list(expected), source)
            except (ValueError, subprocess.SubprocessError, OSError) as exc:
                result["pinets"] = dict(status="OPEN", reason=type(exc).__name__)
            else:
                result["pinets"] = compare(
                    external[list(expected)], actual, "external", initial=initial
                )
                result["pinets"]["binary64"] = external.attrs.get("binary64")
                if diagnostic_window and "outputs" in result["pinets"]:
                    result["diagnostics"] = diagnose(
                        frame,
                        external,
                        result["pinets"]["outputs"],
                        diagnostic_window,
                        gaps="fallback" not in expected,
                    )
        else:
            result["pinets"] = {"status": "OPEN", "reason": "missing local PineTS engine"}
    return result


def mutations(frame):
    """Each mutant must be detected for the intended reason after a clean control."""
    cases = [
        ("window", "ta.sma(close, 5)", "ta.sma(close, 6)", "value"),
        ("wrong source", "ta.sma(close, 5)", "ta.sma(low, 5)", "value"),
        ("history", "close[2]", "close[1]", "value"),
        ("smoothing", "ta.rma(close, 5)", "ta.ema(close, 5)", "value"),
        ("warmup", "close[3]", "nz(close[3])", "value"),
        ("cross direction", "ta.crossover(close, open)", "ta.crossunder(close, open)", "buy"),
        ("pivot confirmation", "ta.pivothigh(2, 2)", "ta.pivothigh(2, 1)", "value"),
        ("multiplier", "close * 1.5", "close * 1.51", "value"),
    ]
    report = {}
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for i, (name, original, changed, key) in enumerate(cases):

            def probe(expr):
                return PREFIX + f'plot({expr}, "{key}")\n'

            good = emitted(probe(original), root / f"base{i}")[1](frame)
            bad = emitted(probe(changed), root / f"change{i}")[1](frame)
            if compare(good, good)["status"] != "PASS":
                raise AssertionError(f"Uninformative control for {name}")
            metric = compare(good, bad)["outputs"][key]
            report[name] = metric["differences"] > 0
        _, run, _ = emitted(SIGNAL_STUDY, root / "signals")
        good = run(frame)
        if compare(good, good)["status"] != "PASS":
            raise AssertionError("Missing signal control transition")
        for key in ("entry", "shade", "buy", "sell"):
            report["lost " + key] = compare(good, good.drop(columns=key)).get("reason") == "schema"
        report["misaligned timestamp"] = (
            compare(good, good.shift(freq="1h")).get("reason") == "index"
        )
        report["delayed entry"] = (
            compare(good, good.assign(entry=good.entry.shift(1)))["status"] == "FAIL"
        )
        report["tiny event drift"] = (
            compare(good, good.assign(entry=good.entry.astype(float) + 1e-12), initial=True)[
                "status"
            ]
            == "FAIL"
        )
        report["regression drift"] = (
            compare(good, good.assign(held=good.held + 1e-6), "regression")["status"] == "FAIL"
        )

        def leak(bars):
            return pd.DataFrame({"value": bars.close.shift(-1)})

        broken = pine.tv.timing(leak, frame, leak(frame), [25, 100])
        report["future access"] = {x[0] for x in broken["failures"]} == {"prefix", "future"}
    return report


def route_checks(frame, root):
    """Distinguish plot-only output from completeness for strategy consumers."""
    result = {}
    flags = frame.close > frame.open
    expected = pd.DataFrame({"Price": frame.close, "Entry": flags, "buy": flags})
    for name in ("default", "signals"):
        folder = root / name
        _, run, sha = emitted(ROUTES, folder, force=name == "signals")
        (folder / "probe.pine").write_text(ROUTES)
        actual = run(frame)
        result[name] = dict(
            compare(expected, actual),
            module_sha256=sha,
            missing=list(expected.columns.difference(actual.columns)),
        )
    return result
