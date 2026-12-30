"""Reproduce the two offline studies per port, including independent reruns."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import expansion_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools.validation_levels import assess, bars_digest
from tools.expansion_reference import market

PROJECT = tv.ROOT / "projects/pine-script-indicator-expansion-001"
STUDY = pine.PROJECT / "pyne_expansion_001.py"


def engine(data, executable):
    labels = [k + s for cols, *_ in oracle.CASES.values() for k in cols for s in ("", "_alt")]
    labels += ["precision"] + ["input_" + k for k in tv.BARS]
    output = pine.execute(data, "pynecore", executable, labels, expansion=True)
    if not output.precision.eq(1.23456789012345).all() or any(
        not output["input_" + k].equals(data[k].astype(float)) for k in tv.BARS
    ):
        raise ValueError("PyneCore input or precision changed")
    return output


def verify(root, executable, bars, archive=None):
    sources = json.loads((PROJECT / "sources.json").read_text())
    cache = {}

    def run(data):
        key = bars_digest(data)
        if key not in cache:
            cache[key] = engine(data, executable)
        return cache[key]

    results = {}
    for name, (labels, _, alternate) in oracle.CASES.items():
        if archive is not None:
            pine.archived(archive, sources[name])
        for suffix, params in (("", {}), ("_alt", alternate)):
            outputs = {k: k + suffix for k in labels}
            spec = dict(
                name=name,
                params=params,
                outputs=outputs,
                decimals=12,
                signals=[k for k in labels if k.endswith("_signal")],
                new_indicator=True,
            )
            folder = root / (name + suffix)
            identity = dict(
                archive_sha256=sources[name]["sha256"], pilot_sha256=tv.sha(Path(__file__))
            )
            analytical = pine.run_case(
                folder / "formula",
                bars,
                spec,
                dict(
                    provider="Independent formula", oracle=tv.sha(Path(oracle.__file__)), **identity
                ),
                lambda data: oracle.reference(data, name, bool(suffix)).rename(columns=outputs),
                "mathematical",
            )
            external = pine.run_case(
                folder / "engine",
                bars,
                spec,
                dict(
                    provider="PyneCore manual port",
                    version=pine.VERSIONS["pynecore"],
                    sha256=tv.sha(STUDY),
                    runner=tv.sha(pine.PROJECT / "pyne_runner.py"),
                    **identity,
                ),
                run,
                "external",
            )
            if analytical["input_sha256"] != external["input_sha256"]:
                raise ValueError("Different inputs")
            result = assess([analytical, external])
            results[name + suffix] = result
            print(name + suffix, result["level"], result["status"], flush=True)
    tv.save_json(root / "levels.json", results)
    return all(r["level"] == "V3" for r in results.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--pyne-python", type=Path, default=tv.ROOT / ".pine-env/python/bin/python")
    parser.add_argument("--output", type=Path, default=PROJECT / "local")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="review-", dir=args.output))
    print(root, flush=True)
    results = [
        verify(root / label, args.pyne_python.absolute(), bars, args.archive)
        for label, bars in (("wave", market()), ("btc", pine.datasets()["btc"]))
    ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
