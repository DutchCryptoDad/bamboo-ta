"""Offline formula, PineTS and native TradingView checks for Expansion 003."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from time import perf_counter

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import expansion_003_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools import validation_levels as levels
from tools.validate_v4 import read_batch

PROJECT = tv.ROOT / "projects/pine-script-indicator-expansion-003"
SOURCES = json.loads((PROJECT / "sources.json").read_text())
LOCAL = PROJECT / "local"


def studies():
    """Link the complete plot set to settings, archive versions and script hashes."""
    packs = {}
    seen = set()
    for path in sorted((PROJECT / "studies").glob("batch_*.pine")):
        code = path.read_text()
        prefix = (
            "bta_"
            + hashlib.sha256(re.sub(r"bta_[0-9a-f]{12}_", "PREFIX", code).encode()).hexdigest()[:12]
            + "_"
        )
        labels = re.findall(r'"(bta_\w+)"', code)
        expected = []
        specs = []
        for key, source in re.findall(r"^// (\w+) \(archive (\d+)\)", code, re.M):
            name = key.removesuffix("_alt")
            case = SOURCES[name]
            if key in seen or int(source) != case["script_id"]:
                raise ValueError(f"Unexpected study {key}")
            seen.add(key)
            outputs = {k: k + key[len(name) :] for k in case["outputs"]}
            expected.extend(outputs.values())
            specs.append(
                dict(
                    id=key,
                    name=name,
                    outputs=outputs,
                    signals=case["signals"],
                    params=case["alternate"] if key != name else {},
                    new_indicator=True,
                    decimals=12,
                )
            )
        expected.extend(("bta_volume", "bta_bar", "bta_precision"))
        if (
            labels != [prefix + k for k in expected]
            or len(set(labels)) != len(labels)
            or len(labels) > 64
        ):
            raise ValueError(f"Plot contract mismatch in {path.name}")
        packs[path.stem] = dict(
            cases=specs,
            context=dict(prefix=prefix, script_file=path.name, script_sha256=tv.sha(path)),
        )
    required = set(SOURCES) | {k + "_alt" for k, v in SOURCES.items() if v["alternate"]}
    if seen != required:
        raise ValueError("Incomplete Expansion 003 studies")
    return packs


def engine_code(code):
    """Express partial extrema, missing inputs and scaling explicitly for PineTS."""
    code = re.sub(
        r"ta\.(highest|lowest)\(([^\n]+?), (\d+)\)",
        lambda m: (
            f"ta.{m[1]}({m[2]}, math.min(bar_index + 1, {m[3]}))"
            if m[2].count("(") == m[2].count(")")
            else m[0]
        ),
        code,
    )
    code = re.sub(r"ta.percentrank\((\w+), 50\)", r"(na(\1) ? na : ta.percentrank(\1, 50))", code)
    code = re.sub(
        r"ta.percentile_linear_interpolation\((\w+), 5, 50.0\)",
        r"(na(\1[4]) ? na : ta.percentile_linear_interpolation(\1, 5, 50.0))",
        code,
    )
    # PineTS rounds intermediate values. Use the homogeneity of population
    # deviation to retain precision for fractional returns and EMA pressure.
    code = re.sub(
        r"ta.stdev\((s(?:31|26)a?_x), (200|\(\d+ - 1\))\)",
        r"(ta.stdev(100000 * \1, \2) / 100000)",
        code,
    )
    return code


def identity(spec, context):
    return dict(
        archive_sha256=SOURCES[spec["name"]]["sha256"],
        context=context,
        pilot_sha256=tv.sha(Path(__file__)),
        settings_sha256=tv.sha(PROJECT / "sources.json"),
        oracle=tv.sha(Path(oracle.__file__)),
        scalar=tv.sha(Path(oracle.scalar.__file__)),
        driver_sha256=tv.sha(Path(pine.__file__)),
        runner=tv.sha(pine.PROJECT / "pinets.cjs"),
        version=pine.VERSIONS["pinets"],
    )


def local_check(root, packs, runtime):
    bars = oracle.market()
    summary = {}
    for batch, pack in packs.items():
        context = pack["context"]
        code = engine_code((PROJECT / "studies" / context["script_file"]).read_text())
        labels = re.findall(r'"(bta_\w+)"', code)
        cache = {}

        def run(data):
            key = levels.bars_digest(data)
            if key not in cache:
                frame = pine.execute(data, "pinets", runtime, labels, code)
                frame.columns = [label.removeprefix(context["prefix"]) for label in labels]
                if not frame.bta_bar.eq(list(range(len(data)))).all():
                    raise ValueError("PineTS bar alignment failed")
                cache[key] = frame
            return cache[key]

        for spec in pack["cases"]:
            key, name = spec["id"], spec["name"]
            source = identity(spec, context)
            start = perf_counter()
            tv.calculate(name, bars, spec["params"])
            elapsed = perf_counter() - start
            analytical = pine.run_case(
                root / key / "formula",
                bars,
                spec,
                dict(source, provider="Independent formula"),
                lambda data: oracle.reference(data, name, key != name).rename(
                    columns=spec["outputs"]
                ),
                "mathematical",
            )
            external = pine.run_case(
                root / key / "engine",
                bars,
                spec,
                dict(source, provider="PineTS", sha256=hashlib.sha256(code.encode()).hexdigest()),
                run,
                "external",
            )
            summary[key] = dict(levels.assess([analytical, external]), seconds=elapsed)
            print(batch, key, summary[key]["level"], summary[key]["status"], flush=True)
    tv.save_json(root / "levels.json", summary)
    return summary


def native(root, packs, evidence, exports, interval):
    reviews = LOCAL / "reviews"
    reviews.mkdir(exist_ok=True)
    summary = {}
    for path in sorted(exports.iterdir()):
        if path.suffix.lower() != ".csv":
            continue
        digest, frames = read_batch(path, packs, interval)
        for batch, frame in frames.items():
            context = packs[batch]["context"]
            for case in packs[batch]["cases"]:
                key = case["id"]
                if key in summary:
                    raise ValueError(f"Duplicate study for {key}")
                prior = []
                for role in ("formula", "engine"):
                    report = json.loads((evidence / key / role / "manifest.json").read_bytes())
                    if any(
                        report["source"].get(k) != v for k, v in identity(case, context).items()
                    ):
                        raise ValueError(f"Rebuild stale evidence for {key}")
                    prior.append(report)
                target = root / key
                spec = dict(case, decimals=frame.attrs["export_decimals"])
                source = dict(
                    provider="TradingView CSV",
                    csv_sha256=digest,
                    dropped_last=True,
                    config_sha256=levels.digest(case),
                    context=context,
                )
                native_report = tv.dossier(target, frame, spec, source, profile="external")
                token = tv.sha(target / "manifest.json")
                native_report["_file_hash"] = token
                review = reviews / f"{key}-{token}.json"
                if not review.exists():
                    template = json.loads((tv.PROJECT / "review-template.json").read_text())
                    tv.save_json(review, dict(template, case=key, manifest_sha256=token))
                summary[key] = levels.assess(
                    prior + [native_report], [json.loads(review.read_bytes())]
                )
    tv.save_json(root / "levels.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument("--exports", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--interval", default="1D")
    args = parser.parse_args()
    if bool(args.exports) != bool(args.evidence):
        parser.error("Use --exports and --evidence together")
    for case in SOURCES.values():
        pine.archived(args.archive, case)
    packs = studies()
    LOCAL.mkdir(exist_ok=True)
    target = "V4" if args.exports else "V3"
    root = Path(tempfile.mkdtemp(dir=LOCAL, prefix=target + "-"))
    print(root, flush=True)
    if args.exports:
        results = native(root, packs, args.evidence, args.exports, args.interval)
    else:
        results = local_check(root, packs, args.pinets.absolute())
    total = sum(len(pack["cases"]) for pack in packs.values())
    passed = sum(v["level"] == target for v in results.values())
    print(target, passed, "/", total, "missing", total - len(results))
    if any(v["failed"] for v in results.values()):
        return 2
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
