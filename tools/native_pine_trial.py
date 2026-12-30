"""Repeat the offline archive trial without replacing the earlier compiler reports."""

import argparse
import json
from pathlib import Path
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.indicator_baselines import compare_baselines
from tools.local_pine import survey
from tools.local_pine.archive import LOCAL
from tools.validate_tradingview import sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--previous", type=Path, default=LOCAL / "trial.jsonl")
    parser.add_argument("--hashes", required=True, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    args = parser.parse_args()
    compare_baselines(check_hashes=args.hashes)
    local = LOCAL.parent.parent / "native-tradingview-compiler-verification/local"
    local.mkdir(mode=0o700, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="archive-", dir=local))
    print(directory, flush=True)
    original = survey.LOCAL
    try:
        survey.LOCAL = directory
        counts = survey.survey(args.archive, True, args.workers)
        comparison = survey.compare_trials(args.previous, directory / "trial.jsonl")
    finally:
        survey.LOCAL = original
        baseline = compare_baselines(check_hashes=args.hashes)
    comparison.update(
        baseline=baseline, before=sha(args.previous), after=sha(directory / "trial.jsonl")
    )
    (directory / "comparison.json").write_text(json.dumps(comparison, indent=2))
    return 2 if comparison["lost"] or any(k.endswith("_difference") for k in counts) else 0


if __name__ == "__main__":
    sys.exit(main())
