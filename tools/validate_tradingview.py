"""Offline indicator evidence and closed-bar checks. Never execute CSV or Pine code."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import inspect
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.validation_levels import assess, bars_digest, digest  # noqa: E402
from tools.validation_profiles import PROFILES, tolerance, same_four_decimals  # noqa: E402
import bamboo_ta as bta  # noqa: E402

PROJECT = ROOT / "projects/indicator-validation-framework"
MANIFEST = ROOT / "tests/baselines/indicator_baseline_manifest.json"
REGISTRY = json.loads(MANIFEST.read_text())["indicators"]
TOL = PROFILES["regression"].atol
BARS = ["open", "high", "low", "close", "volume"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_export(path, interval=None):
    """Preserve duplicate/empty plot labels by assigning stable positional names."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        names = []
        for pos, raw in enumerate(header, 1):
            label = raw.strip() or f"unnamed_{pos}"
            if label.lower() in ["time", *BARS]:
                label = label.lower()
                if label in names:
                    raise ValueError(f"Ambiguous input: {label}")
            name = label
            suffix = 2
            while name in names:
                name = f"{label}#{suffix}"
                suffix += 1
            names.append(name)
        rows = []
        for row in reader:
            if len(row) != len(names):
                raise ValueError(f"Invalid record width at line {reader.line_num}")
            rows.append(row)
    if not set(["time", *BARS]).issubset(names) or len(rows) < 2:
        raise ValueError("Expected time, OHLCV and at least two records")
    raw = pd.DataFrame(rows, columns=names)
    times = raw.pop("time").str.strip()
    if times.str.fullmatch(r"\d{10}|\d{13}").all() and times.str.len().nunique() == 1:
        idx = pd.to_datetime(
            times.astype("int64"), unit="s" if len(times[0]) == 10 else "ms", utc=True
        )
    elif times.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
        # Session date labels, represented at UTC midnight for stable alignment.
        idx = pd.to_datetime(times, format="%Y-%m-%d", utc=True)
    else:
        if not times.str.contains(r"(?:Z|[+-]\d\d:?\d\d)$").all():
            raise ValueError("Use timestamps with timezone or Unix seconds/milliseconds")
        idx = pd.to_datetime(times, utc=True)
    if idx.isna().any() or idx.duplicated().any() or not idx.is_monotonic_increasing:
        raise ValueError("Missing, duplicate or unordered timestamps")
    if interval:
        interval = re.sub(r"^(\d+)d$", r"\1D", interval)
    step = pd.Timedelta(interval) if interval else idx.diff().iloc[1]
    if not idx.diff().iloc[1:].eq(step).all():
        raise ValueError("Unexpected candle cadence or missing candles")
    raw.index = pd.DatetimeIndex(idx)
    # Parse through Python float, avoiding parser-dependent precision reduction.
    frame = raw.apply(
        lambda s: s.map(
            lambda v: np.nan if v.strip().lower() in {"", "na", "nan", "n/a"} else float(v)
        )
    )
    if (
        np.isinf(frame.to_numpy()).any()
        or frame[BARS].isna().any().any()
        or (frame.volume < 0).any()
        or (frame.low > frame[["open", "close"]].min(axis=1)).any()
        or (frame.high < frame[["open", "close"]].max(axis=1)).any()
    ):
        raise ValueError("Invalid OHLCV or infinite plot value")
    frame.attrs["date_only"] = bool(times.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all())
    frame.attrs["labels"] = dict(zip(names, header))
    return frame


def calculate(name, bars, params):
    if name not in REGISTRY or "lookahead" in params:
        raise ValueError("Use a registered calculation in closed-bar mode")
    bindings = REGISTRY[name]["input_bindings"]
    if not set(bindings.values()).issubset(bars.columns):
        raise ValueError(f"{name}: expected input bindings {bindings}")
    inputs = {k: bars[v].copy() for k, v in bindings.items()}
    snapshot = {k: v.copy() for k, v in inputs.items()}
    result = getattr(bta, name)(**inputs, **params, lookahead=False)
    for k in inputs:
        pd.testing.assert_series_equal(inputs[k], snapshot[k], check_exact=True)
    if isinstance(result, tuple) and name == "ichimoku_cloud":
        result = result[0]  # projections are a different timeline
    if isinstance(result, pd.Series):
        result = result.to_frame()
    if not isinstance(result, pd.DataFrame) or result.empty:
        raise ValueError(f"{name}: insufficient history or unsupported result")
    if not result.index.equals(bars.index) or not result.columns.is_unique:
        raise ValueError("Output index or column contract violated")
    return result


def numeric(series):
    return series.to_numpy(dtype=float, na_value=np.nan)


def compare(
    expected, actual, *, exact=False, decimals=None, profile="regression", new_indicator=False
):
    """Allow decimal-prefix agreement only for initial continuous reference checks."""
    if type(new_indicator) is not bool:
        raise ValueError("new_indicator must be a boolean")
    practical = new_indicator and not exact and profile != "regression"
    atol, rtol = tolerance(profile, exact=exact)
    if not expected.index.equals(actual.index):
        raise ValueError("Misaligned timestamps")
    x, y = numeric(expected), numeric(actual)
    both = np.isfinite(x) & np.isfinite(y)
    missing = np.isnan(x) != np.isnan(y)
    errors = np.abs(x - y)
    bad = missing | np.isinf(x) | np.isinf(y) | (both & (errors > atol + rtol * np.abs(x)))
    policy = {}
    if practical:
        strict_count = int(bad.sum())
        for i in np.flatnonzero(both & bad):
            if same_four_decimals(x[i], y[i]):
                bad[i] = False
        policy = dict(
            new_indicator=True,
            accepted_decimals=4,
            strict_differences=strict_count,
            accepted_by_prefix=strict_count - int(bad.sum()),
        )
    n = int(both.sum())
    status = "FAIL" if bad.any() else "MATCH"
    if (
        not exact
        and decimals is not None
        and (type(decimals) is not int or not 0 <= decimals <= 16)
    ):
        raise ValueError("Decimal precision must be an integer from 0 to 16")
    if not n and not bad.any():
        status = "NO_OVERLAP"
    elif exact and not bad.any() and np.unique(x[both]).size < 2:
        status = "NO_TRANSITION"
    elif not exact and n and decimals is None and not bad.any():
        status = "PRECISION_UNKNOWN"
    elif not exact and n and decimals is not None and decimals < (4 if practical else 9):
        status = "INSUFFICIENT_PRECISION"

    def first(a):
        locations = np.flatnonzero(np.isfinite(a))
        return int(locations[0]) if len(locations) else None

    return dict(
        status=status,
        profile=profile,
        atol=atol,
        rtol=rtol,
        compared=n,
        nan_differences=int(missing.sum()),
        reference_first=first(x),
        actual_first=first(y),
        exact=exact,
        maximum=float(errors[both].max()) if n else None,
        differences=int(bad.sum()),
        positions=np.flatnonzero(bad).tolist(),
        **policy,
    )


def timing(run, bars, full, cuts, *, signals=()):
    """Compare every output up to each cut against both independent reruns."""
    failures = []
    tested = 0
    events = []
    for end in cuts:
        if not 0 < end < len(bars):
            continue
        events.append(end)
        changed = bars.copy()
        changed.iloc[end:, :4] *= 1.75
        changed.iloc[end:, 4] *= 3
        for kind, data in (("prefix", bars.iloc[:end]), ("future", changed)):
            trial = run(data)
            if not trial.columns.equals(full.columns) or not trial.index.equals(data.index):
                raise ValueError("Output layout changed during timing check")
            for key in full:
                a = full[key].iloc[:end]
                b = trial[key].iloc[:end]
                exact = key in signals or discrete(key, a)
                if compare(a, b, exact=exact, decimals=16)["differences"]:
                    failures.append([kind, end, key])
            tested += 1
    return {
        "profile": "regression",
        "runs": tested,
        "cuts": events,
        "failures": failures,
        "status": ("FAIL" if failures else "PASS" if tested else "UNTESTED"),
    }


def discrete(key, series):
    # This analytical output is a signed z-score, not a reversal event.
    # An explicit signals mapping still takes precedence in both callers.
    if key == "return_reversal_score" and series.dtype.kind == "f":
        return False
    # A continuous MACD or SMI signal line is not a binary event.
    return (
        series.dtype.kind in "biu"
        or key.lower()
        in {
            "rising",
            "falling",
            "barssince",
            "highestbars",
            "lowestbars",
            "f_bot_fractal",
            "f_top_fractal",
            "f_fractalize",
            "f_findbulldiv",
            "get_trend_state",
            "supertrend_down",
        }
        or bool(
            re.search(
                r"direction|_flag|_div$|buy_signal|sell_signal|_reversal|nwe_trend"
                r"|(?:^|_)(?:dir|cross(?:_?(?:over|under|up|down))?)(?:_|$)",
                key,
                re.I,
            )
        )
    )


def values(series):
    return [float(v) if np.isfinite(v) else None for v in numeric(series)]


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def implementation_hash():
    # Include shared code, accessors and dependencies when combining evidence.
    package = ROOT / "bamboo_ta"
    return digest(
        [
            pd.__version__,
            np.__version__,
            [
                (path.relative_to(package).as_posix(), sha(path))
                for path in sorted(package.rglob("*.py"))
            ],
        ]
    )


def dossier(out, frame, spec, source, cuts=None, reference=None, *, profile="regression"):
    atol, rtol = tolerance(profile)
    name = spec["name"]
    params = spec.get("params", {})
    original_bars = frame[BARS].copy()
    bars = original_bars.copy()
    bindings = spec.get("inputs", {})
    for k, label in bindings.items():
        if k not in BARS or label not in frame or frame[label].isna().any():
            raise ValueError("Expected complete numeric input series")
        bars[k] = frame[label]

    def run(data):
        return calculate(name, data, params)

    result = run(bars)
    if reference is None:
        reference = frame
    if not reference.index.equals(bars.index):
        raise ValueError("Reference index mismatch")
    mapping = spec["outputs"]
    start = spec.get("start", 0)
    if not mapping or not 0 <= start < len(frame):
        raise ValueError("Missing mapping or invalid comparison start")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Duplicate reference mapping")
    if not set(mapping).issubset(result.columns) or not set(mapping.values()).issubset(
        reference.columns
    ):
        raise ValueError(
            f"{name}: verify output mapping against {list(result.columns)} and the CSV header"
        )
    presence = set(spec.get("presence", []))
    if (presence | set(spec.get("signals", []))) - set(mapping):
        raise ValueError("Unmapped signal")
    if cuts is None:
        cuts = sorted({int(len(frame) * p) for p in (0.5, 0.75, 0.9)} | {len(frame) - 1})
        # Skip only prefixes too short to produce a registered output.
        usable = []
        for end in cuts:
            try:
                run(bars.iloc[:end])
            except ValueError as exc:
                if "insufficient history" not in str(exc):
                    raise
            else:
                usable.append(end)
        cuts = usable
    checks = timing(run, bars, result, cuts, signals=presence | set(spec.get("signals", [])))
    metrics, plots = {}, {}
    for key, label in mapping.items():
        ref = reference[label]
        actual = result[key]
        if key in presence:
            if not actual.dropna().isin([0, 1]).all():
                raise ValueError("Plot presence requires a binary output")
            ref = ref.notna().astype(float)
        exact = key in presence or key in spec.get("signals", []) or discrete(key, actual)
        precision = spec.get("decimals")
        comparison = compare(
            ref.iloc[start:],
            actual.iloc[start:],
            exact=exact,
            decimals=precision,
            profile=profile,
            new_indicator=spec.get("new_indicator", False),
        )
        for k in ("actual_first", "reference_first"):
            if comparison[k] is not None:
                comparison[k] += start
        comparison["positions"] = [i + start for i in comparison["positions"]]
        if exact:
            comparison["reference_nonzero"] = int(ref.iloc[start:].dropna().ne(0).sum())
            comparison["actual_nonzero"] = int(actual.iloc[start:].dropna().ne(0).sum())
        # Diagnostics never change the timestamp, acceptance mask or pass criterion.
        delay = spec.get("confirmation_bars", {}).get(key)
        if delay is not None:
            if key not in presence or type(delay) is not int or not 0 < delay < len(frame):
                raise ValueError("A positive confirmation lag requires a presence mapping")
            delayed = ref.shift(delay, fill_value=0).iloc[start:].astype(bool)
            observed = actual.iloc[start:].fillna(0).astype(bool)
            comparison["confirmation_diagnostic"] = dict(
                bars=delay,
                matched=int((delayed & observed).sum()),
                reference_only=int((delayed & ~observed).sum()),
                bamboo_only=int((observed & ~delayed).sum()),
                beyond_end=int(ref.iloc[-delay:].sum()),
            )
        comparison["first_difference"] = (
            str(frame.index[comparison["positions"][0]]) if comparison["positions"] else None
        )
        comparison["reference_first_full"] = next(
            (i for i, v in enumerate(numeric(ref)) if np.isfinite(v)), None
        )
        comparison["actual_first_full"] = next(
            (i for i, v in enumerate(numeric(actual)) if np.isfinite(v)), None
        )
        comparison["excluded_nan_differences"] = int(
            (ref.iloc[:start].isna() != actual.iloc[:start].isna()).sum()
        )
        metrics[key] = comparison
        plots[key] = dict(reference=values(ref), actual=values(actual), **comparison)
    source_path = inspect.getsourcefile(inspect.unwrap(getattr(bta, name)))
    summary = dict(
        source=source,
        version=bta.__version__,
        indicator=name,
        settings=spec,
        module_sha256=sha(Path(source_path)) if source_path else None,
        validator_sha256=sha(Path(__file__)),
        pandas=pd.__version__,
        numpy=np.__version__,
        baseline_manifest=sha(MANIFEST),
        profile=profile,
        atol=atol,
        rtol=rtol,
        rows=len(frame),
        first=str(frame.index[0]),
        last=str(frame.index[-1]),
        timing=checks,
        outputs=metrics,
        visual_review="PENDING",
        unmapped=sorted(set(result) - set(mapping)),
    )
    summary["implementation_sha256"] = implementation_hash()
    summary["input_sha256"] = bars_digest(bars)
    summary["validation"] = assess([summary])
    out.mkdir(exist_ok=True, parents=True)
    save_json(out / "manifest.json", summary)
    with (out / "differences.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "row", "output", "reference", "actual", "absolute_error"])
        for key, series in plots.items():
            for i in series["positions"]:
                x, y = series["reference"][i], series["actual"][i]
                writer.writerow(
                    [frame.index[i], i, key, x, y, abs(x - y) if None not in (x, y) else "missing"]
                )
    payload = dict(
        summary=summary,
        time=[str(t) for t in bars.index],
        plots=plots,
        bars={k: values(original_bars[k]) for k in BARS},
    )
    template = (ROOT / "tools/templates/validation.html").read_text(encoding="utf-8")
    safe = json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    (out / "report.html").write_text(template.replace("/*DATA*/", safe), encoding="utf-8")
    return summary


def dashboard(root):
    links = {k: [] for k in REGISTRY}
    for path in sorted(root.glob("*/*/manifest.json")):
        m = json.loads(path.read_text())
        results = ", ".join(sorted({x["status"] for x in m["outputs"].values()}))
        level = m.get("validation", {}).get("level", "unrated")
        label = f"{level} · {path.parent.parent.name} · {m.get('profile', 'legacy')} · {results} · timing {m['timing']['status']}"
        target = path.with_name("report.html").relative_to(root).as_posix()
        links[m["indicator"]].append(f'<a href="{html.escape(target)}">{html.escape(label)}</a>')
    rows = "".join(
        f"<tr><td>{name}</td><td>{'<br>'.join(items) or 'No evidence'}</td></tr>"
        for name, items in sorted(links.items(), key=lambda p: (not p[1], p[0]))
    )
    page = f"""<!doctype html><meta charset="utf-8"><title>Bamboo TA · Evidence</title>
<style>body{{font:16px system-ui;margin:4% auto;max-width:1040px;color:#183346}}td{{padding:10px;
border-bottom:1px solid #ddd}}a{{color:#006864}}input{{padding:10px;width:60%}}</style>
<h1>Bamboo TA · Validation</h1><p>{sum(bool(v) for v in links.values())} / {len(links)}
functions with reports · Visual review pending · MATCH applies only to the mapped sample.</p>
<input placeholder="Filter by function, dataset or result" oninput="for(const r of document.querySelectorAll('tr'))
r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())"><table>{rows}</table>"""
    (root / "index.html").write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--profile",
        choices=tuple(PROFILES),
        help="Override the batch profile (default for TradingView: external)",
    )
    parser.add_argument("--output", type=Path, default=PROJECT / "local")
    parser.add_argument("--interval")
    parser.add_argument("--drop-last", action="store_true")
    parser.add_argument("--every-from", type=int)
    args = parser.parse_args()
    frame = read_export(args.reference, args.interval)
    print(len(frame), frame.index[0], frame.index[-1], frame.index[1] - frame.index[0])
    print(frame.count().to_string())
    if not args.config:
        return
    config = json.loads(args.config.read_text())
    profile = args.profile or config.get("profile", "external")
    atol, rtol = tolerance(profile)
    print(f"Profile {profile} (atol={atol}, rtol={rtol})")
    context = config.get("context", {})
    if context.get("script_file"):
        script = args.config.parent / context["script_file"]
        if sha(script) != context.get("script_sha256"):
            parser.error("Reference script hash mismatch")
    if args.drop_last:
        frame = frame.iloc[:-1]
    batch = config["batch"]
    if not re.fullmatch("[a-zA-Z0-9_-]+", batch):
        parser.error("Use a simple batch ID")
    source = dict(
        provider="TradingView CSV",
        csv_sha256=sha(args.reference),
        config_sha256=sha(args.config),
        dropped_last=args.drop_last,
        labels=frame.attrs["labels"],
        date_only=frame.attrs["date_only"],
        context=config.get("context", {}),
    )
    ids = [case.get("id", case["name"]) for case in config["cases"]]
    if not ids or len(ids) != len(set(ids)):
        parser.error("Provide at least one case and unique IDs")
    if args.every_from is not None and not 0 < args.every_from < len(frame):
        parser.error("Invalid --every-from")
    failed = False
    for spec in config["cases"]:
        key = spec.get("id", spec["name"])
        if not re.fullmatch("[a-zA-Z0-9_-]+", key):
            parser.error("Invalid case ID")
        cuts = range(args.every_from, len(frame)) if args.every_from else None
        if set(spec["outputs"].values()) & (set(BARS) | set(spec.get("inputs", {}).values())):
            parser.error("Use dedicated plot columns as references")
        report = dossier(args.output / batch / key, frame, spec, source, cuts, profile=profile)
        for col, metric in report["outputs"].items():
            print(
                key,
                col,
                metric["status"],
                metric["compared"],
                metric["differences"],
                metric["maximum"],
            )
            failed |= metric["status"] != "MATCH"
        failed |= report["timing"]["status"] != "PASS"
        if report["unmapped"] or spec.get("start", 0):
            print(
                key,
                "Partial coverage. Unmapped outputs:",
                report["unmapped"],
                "Excluded history:",
                spec.get("start", 0),
            )
    dashboard(args.output)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
