"""Review and compare heterogeneous research results without registering trading signals."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import inspect
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from bamboo_ta import research  # noqa: E402
from bamboo_ta.research._examples import example  # noqa: E402

REFERENCE = ROOT / "tests/baselines/research.json.gz"


def encode(value: Any) -> Any:
    """Preserve labels, ordering, exact event types and missing values across pandas versions."""
    if value is pd.NA or value is pd.NaT:
        return {"missing": str(value)}
    if isinstance(value, pd.DataFrame):
        return {
            "frame": encode(value.columns),
            "index": encode(value.index),
            "values": [encode(value.iloc[:, i].tolist()) for i in range(value.shape[1])],
        }
    if isinstance(value, pd.Series):
        return {
            "series": encode(value.name),
            "index": encode(value.index),
            "values": encode(value.tolist()),
        }
    if isinstance(value, pd.Index):
        return {"index_names": encode(list(value.names)), "labels": encode(value.tolist())}
    if isinstance(value, (pd.Timestamp, pd.Timedelta, np.datetime64, np.timedelta64)):
        return {"time": str(value)}
    if isinstance(value, np.ndarray):
        return {"shape": list(value.shape), "array": encode(value.tolist())}
    if isinstance(value, np.generic):
        return encode(value.item())
    if isinstance(value, dict):
        return {"mapping": [[encode(k), encode(v)] for k, v in value.items()]}
    if isinstance(value, (list, tuple)):
        return {type(value).__name__: [encode(v) for v in value]}
    if isinstance(value, float) and not math.isfinite(value):
        return {"float": str(value)}
    if callable(value):
        return {"callback": value.__qualname__}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(type(value))


def compare(expected: Any, actual: Any, path: str) -> None:
    """Allow only continuous absolute differences up to 1e-9."""
    if type(actual) is type(expected):
        if isinstance(expected, dict) and expected.keys() == actual.keys():
            for key, value in expected.items():
                compare(value, actual[key], f"{path}.{key}")
            return
        if isinstance(expected, list) and len(expected) == len(actual):
            for i, value in enumerate(expected):
                compare(value, actual[i], f"{path}[{i}]")
            return
        if actual == expected or (isinstance(actual, float) and abs(actual - expected) <= 1e-9):
            return
    raise AssertionError(f"Research reference mismatch at {path}")


def record(name: str, alternate: bool) -> dict:
    fn = getattr(research, name)
    kwargs = example(name, alternate)
    inputs = encode(kwargs)
    direct = encode(fn(**kwargs))
    if inputs != encode(kwargs):
        raise AssertionError(f"{name} changed its inputs")
    via_frame = example(name, alternate)
    frame = (
        via_frame.pop("data")
        if next(iter(inspect.signature(fn).parameters), None) == "data" and "data" in via_frame
        else pd.DataFrame()
    )
    accessor = encode(frame.bta.research(name, **via_frame))
    batch = encode(research.run_many({"trial": (name, example(name, alternate))})["trial"])
    if direct != accessor or direct != batch:
        raise AssertionError(f"Call routes disagree on {name}")
    return {"signature": str(inspect.signature(fn)), "inputs": inputs, "result": direct}


def digest(data: Any) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path)
    hashes = parser.add_mutually_exclusive_group()
    hashes.add_argument("--write-hashes", type=Path)
    hashes.add_argument("--check-hashes", type=Path)
    args = parser.parse_args()
    for path in (args.review, args.write_hashes):
        if path and path.resolve().is_relative_to(ROOT):
            parser.error("Use a new temporary file outside the repository")
    records = {f"{n}/{i}": record(n, bool(i)) for n in sorted(research.__all__) for i in range(2)}
    if args.review:
        with args.review.open("xb") as f:
            f.write(gzip.compress(json.dumps(records, allow_nan=False).encode(), mtime=0))
    else:
        compare(json.loads(gzip.decompress(REFERENCE.read_bytes())), records, "research")
    current = {name: digest(data["result"]) for name, data in records.items()}
    if args.write_hashes:
        with args.write_hashes.open("x") as f:
            json.dump(current, f)
    if args.check_hashes and current != json.loads(args.check_hashes.read_text()):
        raise AssertionError("Research result hashes changed")
    print(f"Verified {len(records)} research cases across three call routes.")


if __name__ == "__main__":
    main()
