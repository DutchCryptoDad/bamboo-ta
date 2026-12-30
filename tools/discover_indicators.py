"""Offline screening of archive calculations. Never execute archive text."""

import argparse
from collections import Counter
import hashlib
import json
from multiprocessing import get_context
from pathlib import Path
import re
import sqlite3
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "projects/pine-script-indicator-expansion"))
import overlap as index  # noqa: E402
from tools import validate_tradingview as tv  # noqa: E402
from tools.local_pine.parser import Blocked  # noqa: E402
from tools.local_pine.runtime import evaluate  # noqa: E402
from tools.local_pine.slicing import candidate  # noqa: E402

PROJECT = ROOT / "projects/indicator-discovery-uniqueness"
MARKETS = ("BTC_USDT-1d", "ETH_USDT-1d", "BTC_USDT-4h")
WINDOW = 600
KINDS = {"value", "marker", "alert"}


def select(archive):
    """Reconstruct both cohorts in original rank order and verify frozen evidence."""
    names = index.registry()
    lookup = {index.norm(n): n for n in names}
    lookup.update(index.ALIASES)
    links = index.defaultdict(set)
    for name, spec in names.items():
        for url in spec["provenance"]["sources"]:
            for token in index.TV.findall(url):
                links[token].add(name)
    ports, decisions = index.pinned(), index.load_reviews()
    with index.TRIAL.open() as stream:
        trials = {v["id"]: v for v in map(json.loads, stream)}
    with sqlite3.connect(archive.resolve().as_uri() + "?mode=ro", uri=True) as db:
        records = {
            k: (v, s)
            for k, v, s in db.execute("""
            SELECT s.id,v.version_id,v.source_code FROM scripts s JOIN script_versions v
            ON s.id=v.script_id AND s.canonical_version=v.version_id WHERE s.kind='indicator'
        """)
        }
    groups, first, rest = {}, [], []
    with index.open_inventory() as stream:
        for x in map(json.loads, stream):
            k = x["id"]
            rev, code = records.pop(k)
            trial = trials[k]
            identity = rev, index.digest(code)
            if identity != (x["version_id"], x["actual_sha256"]) or identity != (
                trial["revision"],
                trial["sha256"],
            ):
                raise ValueError(f"Stale archive inputs for {k}")
            status, matches = index.classify(x, ports, decisions, lookup, links)
            if status not in {"components_only", "related_only", "unresolved"}:
                continue
            if (
                x["timing"] == "hold"
                or x["quality_status"] != "candidate"
                or not x["ohlcv_only"]
                or not x["selection_match"]
                or x["reuse"] != "notice_review"
                or x["license"] != "MPL-2.0"
                or "Mozilla Public License" not in code
            ):
                continue
            key = x["projection"] or x["structure_hash"]
            eligible = (
                trial["status"] == "consistent"
                and trial.get("omitted") == 0
                and bool(KINDS.intersection(trial.get("kinds", {})))
            )
            leader = groups.setdefault(key, k) if eligible else None
            row = {
                field: x[field]
                for field in (
                    "id",
                    "name",
                    "timing",
                    "priority",
                    "score",
                    "research_value_score",
                    "algorithm_family",
                )
            }
            row.update(
                revision=rev,
                sha256=identity[1],
                relation=status,
                components=matches,
                semantic=x["semantic_key"],
                structure=key,
                leader=leader,
                prior=trial["status"],
                cohort=1 if leader == k else 2,
            )
            (first if leader == k else rest).append((row, code))
    if records or not first:
        raise ValueError("Incomplete inventory")
    return first, rest


def markets(folder):
    result = {}
    for key in MARKETS:
        data = json.loads((folder / (key + ".json")).read_text())
        bars = pd.DataFrame(data[-1501:-1], columns=["time", *tv.BARS])
        bars.index = pd.to_datetime(bars.pop("time"), unit="ms", utc=True)
        if (
            len(bars) != 1500
            or not np.isfinite(bars.to_numpy()).all()
            or not bars.index.to_series()
            .diff()
            .iloc[1:]
            .eq(pd.Timedelta(key.split("-")[1].replace("d", "D")))
            .all()
            or (bars.high < bars[["low", "open", "close"]].max(axis=1)).any()
            or (bars.low > bars[["open", "close"]].min(axis=1)).any()
            or (bars.volume < 0).any()
        ):
            raise ValueError(f"Invalid market fixture: {key}")
        result[key] = bars.astype(float)
    return result


def alternate(source, plan):
    """Probe one simple window input in memory. Never edit a shared graph literal."""
    for name, value in plan["inputs"].items():
        if (
            type(value) is not int
            or not 2 <= value <= 500
            or not re.search(r"len|period|window|lookback|fast|slow|smooth", name, re.I)
        ):
            continue
        pattern = (
            rf"(?m)^[ \t]*(?:int\s+)?{re.escape(name)}\s*=\s*input(?:\.int)?"
            rf"\s*\(\s*(?:defval\s*=\s*)?({value})(?=\s*[,)])"
        )
        match = re.search(pattern, source)
        if not match:
            continue
        line = source[match.start() :].splitlines()[0]
        if ")" not in line or re.search(r"options|maxval|step", line):
            continue
        new = value + max(1, value // 5)
        other = candidate(source[: match.start(1)] + str(new) + source[match.end(1) :])
        if (
            not other["omitted"]
            and other["inputs"] == {**plan["inputs"], name: new}
            and other["kinds"] == plan["kinds"]
        ):
            return other, f"{name} {value}->{new}"
    return None, "no_supported_window"


def init(data):
    global DATA
    DATA = data


def replay(plan, plain, bars):
    start = time.perf_counter()
    out = evaluate(bars, plan)
    elapsed = (time.perf_counter() - start) * 1000
    if not out.equals(evaluate(bars, plain)):
        raise ValueError("optimization_difference")
    for cut in (750, 1200):
        edited = bars.copy()
        edited.iloc[cut:, :4] *= 1.73
        edited.iloc[cut:, 4] *= 2.4
        if not (
            out.iloc[:cut].equals(evaluate(bars.iloc[:cut], plan))
            and out.iloc[:cut].equals(evaluate(edited, plan).iloc[:cut])
        ):
            raise ValueError("timing_difference")
    return out, elapsed


def screen(job):
    row, code = job
    try:
        plan = candidate(code)
        row["graph"] = index.digest(
            json.dumps([plan["version"], plan["nodes"], list(plan["outputs"].values())])
        )
        row.update(omissions=len(plan["omitted"]), operations=len(plan["nodes"]))
        if plan["omitted"]:
            return dict(row, state="partial", reason=str(plan["omitted"][0][1])[:100]), {}
        keys = [k for k, kind in plan["kinds"].items() if kind in KINDS]
        if not keys:
            return dict(row, state="no_numeric_target"), {}
        plain = candidate(code, optimize=False)
        results, times = [], []
        for bars in DATA.values():
            out, ms = replay(plan, plain, bars)
            results.append(out)
            times.append(ms)
        row.update(ms=round(float(np.median(times)), 3), outputs=len(keys), probe="not_tested")
        arrays = {}
        for k in keys:
            values = np.stack([tv.numeric(frame[k])[-WINDOW:] for frame in results])
            arrays[k] = (plan["kinds"][k], values)
        if row["prior"] == "consistent":
            try:
                alt, row["probe"] = alternate(code, plan)
                if alt:
                    for m, bars in enumerate(DATA.values()):
                        changed = evaluate(bars, alt)
                        for k in keys:
                            arrays.setdefault((k,), ("alternate", np.empty_like(arrays[k][1])))[1][
                                m
                            ] = tv.numeric(changed[k])[-WINDOW:]
            except (Blocked, ArithmeticError, ValueError, TypeError, KeyError):
                arrays = {k: arrays[k] for k in keys}
                row["probe"] = "unsupported"
        return dict(row, state="replayed"), arrays
    except (Blocked, ArithmeticError, ValueError, TypeError, KeyError) as err:
        return dict(row, state="blocked", reason=str(err)[:100]), {}


def reference_frame(name, bars):
    bindings = tv.REGISTRY[name]["input_bindings"]
    if set(bindings.values()) <= set(tv.BARS):
        return tv.calculate(name, bars, {})
    # Only use inputs derivable from these bars. Never invent trade labels.
    context = {k: bars[k].copy() for k in bars}
    dated = bars.assign(date=bars.index)
    context.update(
        dated_ohlcv=dated,
        synthetic_ohlcv=dated.reset_index(drop=True),
        slow_close=bars.close.rolling(8).mean().fillna(bars.close),
        trend=(bars.close > bars.close.shift()).astype(int),
        timestamp_series=bars.index.to_series(),
        close_array=bars.close.to_numpy(copy=True),
    )
    out = getattr(tv.bta, name)(**{k: context[v] for k, v in bindings.items()}, lookahead=False)
    if isinstance(out, pd.Series):
        out = out.to_frame()
    if (
        not isinstance(out, pd.DataFrame)
        or not out.columns.is_unique
        or not (
            out.index.equals(bars.index)
            or (
                "synthetic_ohlcv" in bindings.values()
                and out.index.equals(pd.RangeIndex(len(bars)))
            )
        )
    ):
        raise ValueError("No aligned frame")
    return out


def references(data):
    refs, excluded = {}, {}
    for name in tv.REGISTRY:
        try:
            frames = [reference_frame(name, bars) for bars in data.values()]
            for col in frames[0]:
                if all(col in f and pd.api.types.is_numeric_dtype(f[col]) for f in frames):
                    refs[f"{name}.{col}"] = (
                        "value",
                        np.stack([tv.numeric(f[col])[-WINDOW:] for f in frames]),
                    )
            if not any(k.startswith(name + ".") for k in refs):
                excluded[name] = "No numeric output"
        except (
            ValueError,
            KeyError,
            TypeError,
            NotImplementedError,
            AttributeError,
            IndexError,
        ) as err:
            excluded[name] = str(err)[:100]
    for key in tv.BARS:
        refs["raw." + key] = (
            "value",
            np.stack([tv.numeric(f[key])[-WINDOW:] for f in data.values()]),
        )
    return refs, excluded


def channel(kind, values):
    """Require comparable observations on every market. Never fill gaps."""
    if not np.isfinite(values).all():
        return "missing"
    if np.isin(values, [0, 1]).all():
        active = values.sum(axis=1)
        return "event" if np.minimum(active, values.shape[1] - active).min() >= 10 else "rare"
    if kind in {"alert", "marker"}:
        return "ambiguous"
    if any(len(np.unique(x)) < 10 for x in values):
        return "low_variation"
    if np.any(np.std(np.diff(values), axis=1) == 0):
        return "constant_change"
    return "continuous"


def scale(x):
    centered = x - x.mean(axis=-1, keepdims=True)
    norm = np.linalg.norm(centered, axis=-1, keepdims=True)
    return np.divide(centered, norm, out=np.zeros_like(centered), where=norm != 0)


def scores(x, y, event):
    """Rows are outputs. Return the weakest of three market comparisons."""
    result = np.ones((len(x), len(y)))
    for a, b in zip(x.transpose(1, 0, 2), y.transpose(1, 0, 2)):
        if event:
            both = a @ b.T
            score = both / (a.sum(axis=1)[:, None] + b.sum(axis=1) - both)
        else:
            level = scale(a) @ scale(b).T
            delta = scale(np.diff(a)) @ scale(np.diff(b)).T
            score = np.maximum(0, np.minimum(abs(level), np.sign(level) * delta))
        np.minimum(result, score, out=result)
    return result


def detail(a, b, event):
    if event:
        return [
            dict(
                intersection=int((x * y).sum()),
                union=int(np.maximum(x, y).sum()),
                mismatches=int((x != y).sum()),
            )
            for x, y in zip(a, b)
        ]
    return [
        dict(
            level=round(float(scale(x) @ scale(y)), 6),
            change=round(float(scale(np.diff(x)) @ scale(np.diff(y))), 6),
            direction=round(float(np.mean(np.sign(np.diff(x)) == np.sign(np.diff(y)))), 4),
        )
        for x, y in zip(a, b)
    ]


def regime_checks(a, b, event, regimes):
    """Compare the same nearest reference in trailing down, flat and up regimes."""
    result = []
    for x, y, labels in zip(a, b, regimes):
        groups = {}
        for label in (-1, 0, 1):
            mask = labels == label
            if event:
                union = int(np.maximum(x, y)[mask].sum())
                value = (x * y)[mask].sum() / union if union >= 5 else None
            else:
                # Take differences before masking to avoid joining nonadjacent bars.
                u, v = np.diff(x)[mask[1:]], np.diff(y)[mask[1:]]
                value = scale(u) @ scale(v) if len(u) >= 30 and u.std() and v.std() else None
            groups[str(label)] = None if value is None else round(float(value), 6)
        result.append(groups)
    return result


def compare(rows, refs, results, regimes):
    banks = {"event": [], "continuous": []}
    for key, (kind, values) in refs.items():
        group = channel(kind, values)
        if group in banks:
            banks[group].append((0, key, values))
    coverage = {key: len(bank) for key, bank in banks.items()}
    names = {name.split(".")[0] for bank in banks.values() for _, name, _ in bank}
    coverage["indicators"] = len(names - {"raw"})
    coverage["uncompared"] = sorted(set(tv.REGISTRY) - names)
    offsets = {key: len(bank) for key, bank in banks.items()}
    for row in rows:
        series = results[row["id"]]
        row.update(matches=[], skipped={})
        if row["state"] != "replayed":
            continue
        for key, (kind, values) in series.items():
            if isinstance(key, tuple):
                continue
            group = channel(kind, values)
            if group in banks:
                banks[group].append((row["id"], key, values))
            else:
                row["skipped"][key] = group
    lookup = {row["id"]: row for row in rows}
    for group, bank in banks.items():
        start = offsets[group]
        if start == len(bank):
            continue
        if not start:
            raise ValueError("No reference for " + group)
        event = group == "event"
        ids = np.array([v[0] for v in bank])
        values = np.stack([v[2] for v in bank])
        for pos in range(start, len(bank), 128):
            block = values[pos : pos + 128]
            matrix = scores(block, values, event)
            matrix[ids[pos : pos + len(block), None] == ids] = -1
            for i, vector in enumerate(matrix):
                sid, label, a = bank[pos + i]
                j = int(vector[:start].argmax())
                peer = start + int(vector[start:].argmax())
                b = values[j]
                match = dict(
                    label=label,
                    kind=group,
                    reference=bank[j][1],
                    similarity=float(vector[j]),
                    exact=bool(np.array_equal(a, b)),
                    markets=detail(a, b, event),
                    regimes=regime_checks(a, b, event, regimes),
                    peer_similarity=float(vector[peer]),
                    peer=bank[peer][:2] if vector[peer] >= 0 else None,
                )
                alt = results[sid].get((label,))
                if alt and channel(alt[0] if not event else "alert", alt[1]) == group:
                    other = scores(alt[1][None], values, event)[0]
                    other[ids == sid] = -1
                    match["alternate_similarity"] = float(other[:start].max())
                    match["alternate_peer"] = float(other[start:].max())
                    match["changed"] = int((a != alt[1]).sum())
                lookup[sid]["matches"].append(match)
    return coverage


def decide(row):
    """Conservative triage. No automatic equivalence or trading value verdict."""
    if row["priority"] == "hold":
        return "hold"
    if row["state"] != "replayed" or row["prior"] != "consistent":
        return "compiler_review"
    if not row["matches"]:
        return "insufficient_data"
    best = min(row["matches"], key=lambda m: max(m["similarity"], m["peer_similarity"]))
    row["focus"] = best["label"]
    if row["skipped"]:
        return "incomplete_outputs"
    if all(m["exact"] for m in row["matches"]):
        return "sample_match"
    if all(m["similarity"] >= 0.95 for m in row["matches"]):
        return "likely_overlap"
    if best["peer_similarity"] >= 0.95:
        return "peer_review"
    if (
        max(
            best["similarity"],
            best["peer_similarity"],
            best.get("alternate_similarity", 0),
            best.get("alternate_peer", 0),
        )
        >= 0.80
    ):
        return "mixed"
    if row["timing"] != "unflagged":
        return "timing_review"
    return "priority_review" if best.get("changed", 0) else "parameter_review"


def run(archive, folder, workers, output):
    cohorts = select(archive)
    data = markets(folder)
    refs, excluded = references(data)
    regimes = []
    for frame in data.values():
        returns = frame.close.pct_change(30).iloc[-WINDOW:].to_numpy()
        regimes.append(np.where(returns < -0.05, -1, np.where(returns > 0.05, 1, 0)))
    report = dict(
        markets={
            k: dict(
                start=str(v.index[0]),
                end=str(v.index[-1]),
                sha256=hashlib.sha256(v.to_csv().encode()).hexdigest(),
            )
            for k, v in data.items()
        },
        excluded=excluded,
        stages=[],
    )
    rows, results = [], {}
    with get_context("spawn").Pool(workers, initializer=init, initargs=(data,)) as pool:
        for batch in cohorts:
            for row, arrays in pool.imap(screen, batch, chunksize=8):
                rows.append(row)
                results[row["id"]] = arrays
            coverage = compare(rows, refs, results, regimes)
            for row in rows:
                row["decision"] = decide(row)
                if len(report["stages"]) == 0:
                    row["first_decision"] = row["decision"]
            summary = dict(
                total=len(rows),
                states=Counter(r["state"] for r in rows),
                decisions=Counter(r["decision"] for r in rows),
            )
            print(summary, flush=True)
            report["stages"].append(summary)
    report.update(
        coverage=coverage, rows=rows, regimes=[dict(Counter(map(str, r))) for r in regimes]
    )
    if output.resolve().is_relative_to(ROOT) and not output.resolve().is_relative_to(
        PROJECT / "local"
    ):
        raise ValueError("Keep local discovery results out of Git")
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x", encoding="utf-8") as file:
        json.dump(report, file, allow_nan=False, ensure_ascii=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", required=True, type=Path)
    cli.add_argument("--markets", required=True, type=Path)
    cli.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    run(args.archive, args.markets, args.workers, args.output)
