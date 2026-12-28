"""Reproduce the two offline studies per port, including independent reruns."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import expansion_002_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools.validation_levels import assess, bars_digest
from tools.validation_pilot import fixture

PROJECT = tv.ROOT / "projects/pine-script-indicator-expansion-002"
STUDY = pine.PROJECT / "pyne_expansion_002.py"


def market():
    bars = fixture(n=800)
    rng = np.random.default_rng(202612)
    t = np.arange(len(bars))
    c = bars.close + rng.normal(0, 0.85, len(t))
    c.iloc[[120, 310, 560]] += 25
    c.iloc[[200, 400, 690]] -= 25
    bars.close = c
    bars.open = c + rng.normal(0, 1.5, len(t))
    bars.high = np.maximum(c, bars.open) + rng.uniform(0.1, 2, len(t))
    bars.low = np.minimum(c, bars.open) - rng.uniform(0.1, 2, len(t))
    bars.volume = rng.integers(10, 500, len(t)).astype(float)
    return bars


def engine(data, executable):
    labels = [k+s for entry in oracle.CASES.values() for k in entry["outputs"] for s in ("", "_alt")]
    labels += ["precision"] + ["input_"+k for k in tv.BARS]
    output = pine.execute(data, "pynecore", executable, labels, expansion="002")
    if not output.precision.eq(1.23456789012345).all() or any(
            not output["input_"+k].equals(data[k].astype(float)) for k in tv.BARS):
        raise ValueError("PyneCore input or precision changed")
    return output


def verify(root, executable, bars, archive=None):
    sources = oracle.CASES
    cache = {}

    def run(data):
        key = bars_digest(data)
        if key not in cache:
            cache[key] = engine(data, executable)
        return cache[key]

    results = {}
    for name, case in oracle.CASES.items():
        labels, alternate = case["outputs"], case["alternate"]
        if archive is not None:
            pine.archived(archive, sources[name])
        for suffix, params in (("", {}), ("_alt", alternate)):
            outputs = {k: k+suffix for k in labels}
            spec = dict(name=name, params=params, outputs=outputs, decimals=12,
                        signals=case["signals"], new_indicator=True)
            folder = root/(name+suffix)
            identity = dict(archive_sha256=sources[name]["sha256"], pilot_sha256=tv.sha(Path(__file__)))
            analytical = pine.run_case(
                folder/"formula", bars, spec,
                dict(provider="Independent formula", oracle=tv.sha(Path(oracle.__file__)), **identity),
                lambda data: oracle.reference(data, name, bool(suffix)).rename(columns=outputs),
                "mathematical")
            external = pine.run_case(
                folder/"engine", bars, spec,
                dict(provider="PyneCore manual port", version=pine.VERSIONS["pynecore"],
                     sha256=tv.sha(STUDY), runner=tv.sha(pine.PROJECT/"pyne_runner.py"), **identity),
                run, "external")
            if analytical["input_sha256"] != external["input_sha256"]:
                raise ValueError("Different inputs")
            result = assess([analytical, external])
            if not result["failed"] and result["level"] != "V3":
                result["status"] = "OPEN"
            results[name+suffix] = result
            print(name+suffix, result["level"], result["status"], flush=True)
    tv.save_json(root/"levels.json", results)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--pyne-python", type=Path, default=tv.ROOT/".pine-env/python/bin/python")
    parser.add_argument("--output", type=Path, default=PROJECT/"local")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="review-", dir=args.output))
    print(root, flush=True)
    groups = {}
    for label, bars in (("wave", market()), ("btc", pine.datasets()["btc"])):
        print(label, flush=True)
        groups[label] = verify(root/label, args.pyne_python.absolute(), bars, args.archive)

    # Keep incomplete individual markets visible. A failure anywhere blocks
    # the configuration even when the other dataset provides full evidence.
    combined = {}
    for name in groups["wave"]:
        reports = [json.loads((root/m/name/r/"manifest.json").read_text())
                   for m in groups for r in ("formula", "engine")]
        combined[name] = assess(reports)
    tv.save_json(root/"levels.json", combined)
    failed = any(r["failed"] for r in combined.values())
    incomplete = [(m, k) for m in groups for k, r in groups[m].items() if r["level"] != "V3"]
    print("Individual cases below V3:", incomplete)
    print("Combined V3:", sum(r["level"] == "V3" for r in combined.values()), "/", len(combined))
    if failed:
        return 2
    return 1 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
