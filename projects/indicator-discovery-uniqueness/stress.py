"""Recheck priority outputs on synthetic edge cases, without changing any source."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.discover_indicators import PROJECT, candidate, evaluate, index


def stress(code, output):
    plan = candidate(code)
    t = np.arange(600)
    close = 100 + 3 * np.sin(t / 8) + np.sin(t / 3)
    bars = pd.DataFrame(dict(open=close-.1, high=close+.3, low=close-.4,
                             close=close, volume=100 + t % 17))
    flat = bars.copy()
    flat.iloc[:, :4] = 100.
    pause = bars.copy()
    pause.iloc[300:450, :4] = 100.
    pause.iloc[300:450, 4] = 0
    for case, frame in [("flat", flat), ("zero_volume", bars.assign(volume=0.)), ("resumed", pause)]:
        try:
            values = evaluate(frame, plan)[output].iloc[-50:].to_numpy(dtype=float)
            if not np.isfinite(values).all():
                yield case
        except (ValueError, ArithmeticError, TypeError):
            yield case


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", required=True, type=Path)
    args = cli.parse_args()
    rows = json.loads((PROJECT / "local/discovery.json").read_text())["rows"]
    with sqlite3.connect(args.archive.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for row in rows:
            if row["decision"] != "priority_review":
                continue
            source, = db.execute("SELECT source_code FROM script_versions WHERE script_id=? AND version_id=?",
                                 (row["id"], row["revision"])).fetchone()
            if index.digest(source) != row["sha256"]:
                raise ValueError("Source changed")
            print(row["id"], *stress(source, row["focus"]))
