"""Cross-check every archive ID, local record, group and published roll-up."""

from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3
import sys

from inventory import HERE, open_inventory, digest, registry, projection


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(path):
    if not __debug__:
        raise RuntimeError("Run without -O")
    expected = {}
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for i, v, code in db.execute("""
            SELECT id, version_id, source_code FROM scripts
            JOIN script_versions ON canonical_version=version_id WHERE kind='indicator'
        """):
            expected[i] = (v, digest(code))
    stats = json.loads((HERE / "summary.json").read_text())
    rows = read("screening.csv")
    assert len(rows) == len(expected) == stats["count"] == 51944
    assert {int(r["id"]) for r in rows} == set(expected)
    assert stats["input_digest"] == digest(json.dumps(sorted((i, h) for i, (_, h) in expected.items())))
    assert stats["registry"] == 267  # Frozen A–F screening snapshot.
    assert projection("a = ta.sma(close, 9)\nplot(a)")[1] == "sma"
    assert projection("if cond\n    a := 2\nplot(a)") == ("", "")
    assert projection("plot(close)")[0] != projection("plot(high)")[0]
    signatures = {}
    totals, evidence, tiers, structures = Counter(), Counter(), Counter(), set()
    with open_inventory() as stream:
        for rank, (line, public) in enumerate(zip(stream, rows, strict=True), 1):
            row = json.loads(line)
            i = row["id"]
            assert (row["version_id"], row["actual_sha256"]) == expected[i]
            assert row["source_verified"] and row["rank"] == rank
            assert row["selection_match"] or row["preparation"] == "removed_fmz_header"
            assert all(v == ("" if row[k] is None else str(row[k])) for k, v in public.items())
            if row["priority"] == "P1":
                assert row["ohlcv_only"] and not row["warnings"] and row["score"] >= 80
                assert row["author"] and row["url"] and row["selection_match"]
                assert row["reuse"] == "notice_review" and row["c_engine_compatible"] == "candidate"
            for k in ("actual_sha256", "projection", "structure_hash", "logic_hash", "variant_hash", "semantic_key"):
                if row[k]:
                    assert signatures.setdefault((k, row[k]), i) == row[k + "_leader"]
            for key in ("components", "related", "title_hits"):
                for f in filter(None, row[key].split("|")):
                    evidence[f, key] += 1
            for key in ("theme", "gap_calls"):
                for f in filter(None, row[key].split("|")):
                    tiers[f, key, row["priority"]] += 1
                    structures.add((f, key, row["structure_hash"]))
            for key in ("priority", "class", "timing", "reuse", "license"):
                totals[key, str(row[key])] += 1
    for (key, value), count in totals.items():
        assert stats[key][value] == count
    coverage = read("coverage.csv")
    screened = {r["function"] for r in coverage}
    assert len(screened) == stats["registry"]
    from overlap import pinned
    additions = {name for name, _ in pinned().values()}
    assert screened | additions == set(registry())
    for r in coverage:
        for k in ("components", "related", "title_hits"):
            assert int(r[k]) == evidence[r["function"], k]
    targets = read("targets.csv")
    assert {(r["target"], r["evidence"]) for r in targets} == {(f, k) for f, k, _ in tiers}
    counts = Counter((f, k) for f, k, _ in structures)
    for r in targets:
        pair = r["target"], r["evidence"]
        assert counts[pair] == int(r["structures"])
        assert sum(int(r[t]) for t in stats["priority"]) == int(r["scripts"])
        for t in stats["priority"]:
            assert tiers[pair + (t,)] == int(r[t])
    decisions = read("decisions.csv")
    assert len(decisions) == len(targets)
    assert {r["target"] for r in decisions} == {r["target"] for r in targets}
    assert all(r["comparison_or_test"] and None not in r for r in decisions)
    backlog = read("backlog.csv")
    assert len(backlog) == stats["semantic_key"]["unique"]
    assert {r["leader"]: int(r["members"]) for r in backlog} == Counter(
        r["semantic_key_leader"] for r in rows
    )
    reviews = read("review.csv")
    assert sorted(r["id"] for r in reviews) == sorted(r["id"] for r in rows if r["priority"] == "P1")
    print(f"Verified {len(rows)} scripts, {len(coverage)} functions, {len(targets)} targets and {len(reviews)} reviews.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
