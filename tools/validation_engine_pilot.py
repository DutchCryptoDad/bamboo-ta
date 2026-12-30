"""Reproduce the ten fixed V2 configurations in an isolated offline PyneCore process."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools.validation_levels import assess, bars_digest
from tools.validation_pilot import ANALYTICAL, fixture, pilot, signal_wave

PYTHON = tv.ROOT / ".pine-env/python/bin/python"
STUDY = pine.PROJECT / "pyne_pilot.py"
# The MACD signal line is a continuous EMA. Only these plots encode discrete states.
SIGNALS = {
    "direction",
    "kernel_direction",
    "reversal",
    "atlas_zone",
    "chop_zone",
    "regular_bearish_div",
    "regular_bullish_div",
    "hidden_bearish_div",
    "hidden_bullish_div",
    "long_trend_signal",
    "short_trend_signal",
    "long_counter_signal",
    "short_counter_signal",
    "buy_signal",
    "sell_signal",
}
LABELS = sorted(
    {label for _, outputs in ANALYTICAL.values() for label in outputs.values()}
    | {"precision", "input_close"}
)


def engine_output(bars, executable):
    result = pine.execute(bars, "pynecore", executable, LABELS, pilot=True)
    # Check every transport including truncated and perturbed data before scoring.
    if not result.precision.eq(1.23456789012345).all() or not result.input_close.equals(bars.close):
        raise ValueError("PyneCore calibration or price transport mismatch")
    return result


def score(root, name, bars, run):
    params, outputs = ANALYTICAL[name]
    signals = [k for k, label in outputs.items() if label in SIGNALS]
    spec = dict(name=name, params=params, outputs=outputs, signals=signals, decimals=12)
    source = dict(
        provider="PyneCore manual port",
        version=pine.VERSIONS["pynecore"],
        sha256=tv.sha(STUDY),
        runner=tv.sha(pine.PROJECT / "pyne_runner.py"),
        pilot_sha256=tv.sha(Path(__file__)),
        calibration=1.23456789012345,
    )
    cuts = [100, 120, 159] if name == "double_macd_x" else [80, 120, 159]
    external = pine.run_case(
        root / "pynecore" / name, bars, spec, source, run, "external", cuts=cuts
    )
    math_file = root / "analytical" / name / "manifest.json"
    analytical = json.loads(math_file.read_bytes())
    if analytical["input_sha256"] != external["input_sha256"]:
        raise ValueError("The two pilots used different bars")
    result = assess([analytical, external])
    result.update(
        mathematical_manifest=tv.sha(math_file),
        external_manifest=tv.sha(root / "pynecore" / name / "manifest.json"),
        engine_status=pine.verdict(external),
    )
    tv.save_json(root / "pynecore" / name / "levels.json", result)
    return result


def verify(root, executable, snapshot):
    if pilot(root):
        raise ValueError("Independent formula pilot failed")
    cache = {}

    def run(bars):
        identity = bars_digest(bars)
        if identity not in cache:
            cache[identity] = engine_output(bars, executable)
        return cache[identity]

    results = {}
    for name in ANALYTICAL:
        bars = signal_wave() if name == "double_macd_x" else fixture()
        result = score(root, name, bars, run)
        results[name] = result
        print(name, result["level"], result["engine_status"], flush=True)
        pine.compare_baselines(check_hashes=snapshot)
    tv.dashboard(root)
    tv.save_json(root / "levels.json", results)
    return all(r["level"] == "V3" and r["engine_status"] == "PASS" for r in results.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pyne-python", type=Path, default=PYTHON)
    parser.add_argument("--hashes", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=tv.PROJECT / "local")
    args = parser.parse_args()
    if not args.pyne_python.is_file():
        parser.error("Provide the isolated PyneCore interpreter with --pyne-python")
    pine.compare_baselines(check_hashes=args.hashes)
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="v3-", dir=args.output))
    print(root, flush=True)
    return 0 if verify(root, args.pyne_python.absolute(), args.hashes) else 1


if __name__ == "__main__":
    sys.exit(main())
