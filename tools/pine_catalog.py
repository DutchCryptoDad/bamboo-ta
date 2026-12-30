"""Read-only crosswalk to the attributed PyneSys measurement tables."""

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "projects/automated-pine-script-validation"
REV = "99886304e87d538b3d3206fb774d64ad6a25b90f"
REPO = "https://github.com/PyneSys/pyne-in-the-wild"
FILES = {
    "corpus/manifest.csv": "cb8671a690d38f4d2a26899233ed1039924e5eb780be73a559212335a5a2227f",
    "results/results.csv": "65d6e5967d6233184e0a22b053532fb16787135a5e04ede28da3eb0d7c551105",
    "results/tests.csv": "17abcb204c826b0c0c2f22ab13cdbac02dee5d0ddb8b288a1b4049d36472c696",
}
LINK = re.compile(r"tradingview\.com/(?:script|v)/([a-zA-Z0-9]{8})\b")


def read_tables(folder, download=False):
    for name, digest in FILES.items():
        path = folder / name
        if download and not path.exists():
            url = f"https://raw.githubusercontent.com/PyneSys/pyne-in-the-wild/{REV}/{name}"
            with urllib.request.urlopen(url, timeout=40) as response:
                data = response.read(5000000)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Unverified download: {name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unverified catalog: {name}")
        with path.open(encoding="utf-8", newline="") as stream:
            yield list(csv.DictReader(stream))


def crosswalk(database, tables):
    manifest, primary, extra = tables
    by_id, by_hash, results = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in manifest:
        if row["kind"] != "indicator":
            continue
        for key in LINK.findall(row["tv_url"]):
            by_id[key].append(row)
        by_hash[row["sha256"]].append(row)
    for row in primary + extra:
        results[row["id"], row["sha256"]].append(
            {
                field: row[field]
                for field in (
                    "symbol",
                    "timeframe",
                    "status",
                    "plot_exact_pct",
                    "plot_bars_numeric",
                    "compared_at",
                )
            }
        )
    counts, matches = Counter(), []
    query = """SELECT s.id, v.version_id, v.tradingview_id, v.source_code
               FROM scripts s JOIN script_versions v ON v.version_id=s.canonical_version
               AND v.script_id=s.id WHERE s.kind='indicator' ORDER BY s.id"""
    for script, version, tv_id, code in database.execute(query):
        digest = hashlib.sha256(code.encode()).hexdigest()
        # A citation in a script may point to a component or a different revision.
        if digest in by_hash:
            kind, candidates = "source_hash", by_hash[digest]
        elif tv_id in by_id:
            kind, candidates = "id_only", by_id[tv_id]
        else:
            candidates = [r for key in sorted(set(LINK.findall(code))) for r in by_id.get(key, [])]
            kind = "citation_only" if candidates else "unlinked"
        counts[kind] += 1
        for entry in candidates:
            matches.append(
                dict(
                    script=script,
                    version=version,
                    kind=kind,
                    local_hash=digest,
                    external_hash=entry["sha256"],
                    url=entry["tv_url"],
                    measurements=results[entry["id"], entry["sha256"]],
                )
            )
    return dict(credit=f"PyneSys, CC BY 4.0, {REPO}/tree/{REV}", counts=counts, matches=matches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--download", action="store_true", help="Fetch missing pinned public CSVs")
    parser.add_argument("--local", type=Path, default=PROJECT / "local")
    args = parser.parse_args()
    tables = list(read_tables(args.local / "wild", args.download))
    with sqlite3.connect(args.archive.resolve().as_uri() + "?mode=ro", uri=True) as db:
        data = crosswalk(db, tables)
    (args.local / "catalog.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(data["counts"])


if __name__ == "__main__":
    main()
