"""Refresh the read-only archive comparison. Only reviewed IDs can enter the queue."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sqlite3

from inventory import CALLS, HERE, LOCAL, digest, norm, open_inventory, registry

TRIAL = HERE.parent / "native-tradingview-compiler-verification/local/v3-trial.jsonl"
ALIASES = {
    "bollinger band": "bollinger_bands", "bollinger bands b": "bollinger_bands_percent_b",
    "stochastic oscillator": "stochastics_oscillator", "stoch rsi": "stochastic_rsi",
    "super trend": "supertrend", "ichimoku": "ichimoku_cloud",
    "choppiness": "choppiness_index", "cvd": "cumulative_volume_delta",
    "squeeze momentum": "squeeze_momentum", "atr percentile": "atr_percentile_rank",
    "schwager volatility ratio": "schwager_volatility_ratio",
    "volatility ratio jack d schwager": "schwager_volatility_ratio",
    "double macd x": "double_macd_x", "doble macd x": "double_macd_x",
    "williams vix fix": "williams_vix_fix", "adx": "average_directional_index",
    "kama": "kaufmans_adaptive_moving_average", "ema": "exponential_moving_average",
    "sma": "simple_moving_average", "rsi": "relative_strength_index",
    "atr": "average_true_range", "obv": "on_balance_volume",
    "vwap": "volume_weighted_average_price", "mfi": "money_flow_index",
    "cci": "commodity_channel_index", "hma": "hull_moving_average",
}
TV = re.compile(r"(?:tradingview\.com/script/|/tradingview/)([a-zA-Z0-9]{8})(?:[-_/]|$)")


EXPANSION_007 = HERE.parent / "pine-script-indicator-expansion-007"
EXCLUDED = frozenset(json.loads((EXPANSION_007 / "excluded.json").read_text()))


def pinned():
    ports = json.loads((HERE.parent/"pine-script-indicator-expansion-001/sources.json").read_text())
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-002/sources.json").read_text()))
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-003/sources.json").read_text()))
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-004/sources.json").read_text()))
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-005/sources.json").read_text()))
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-006/sources.json").read_text()))
    ports.update(json.loads((EXPANSION_007 / "sources.json").read_text()))
    ports.update(json.loads((HERE.parent / "pine-script-indicator-expansion-008/sources.json").read_text()))
    ports.update(json.loads((HERE.parent/"pine-script-indicator-expansion-009/sources.json").read_text()))
    squeeze = json.loads((HERE.parent/"automated-pine-script-validation/squeeze_momentum.json").read_text())
    ports[squeeze["name"]] = squeeze
    return {entry["script_id"]: (name, entry) for name, entry in ports.items()}


def load_reviews():
    with (HERE/"future.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    decisions = {int(row["id"]): row for row in rows}
    if len(decisions) != len(rows):
        raise ValueError("Duplicate review ID")
    return decisions


def classify(row, ports, reviews, names, citations):
    key = row["id"]
    if key in EXCLUDED:
        return "excluded", ""
    if key in ports:
        name, port = ports[key]
        if (row["version_id"], row["actual_sha256"]) != (port["version_id"], port["sha256"]):
            raise ValueError(f"Stale port {key}")
        return "ported", name
    if row["class"] in ("H", "G"):
        return ("quarantine" if row["class"] == "H" else "visual_review"), ""
    if key in reviews:
        item = reviews[key]
        return item["decision"], item["compare_with"]
    matches = set()
    for url in (row["archive_url"], row["url"]):
        for token in TV.findall(url or ""):
            matches.update(citations.get(token, ()))
    if matches:
        return "source_link", "|".join(sorted(matches))
    if row["class"] in ("A", "B"):
        return "direct_plot", CALLS[row["direct"]]
    title = norm(row["name"])
    if title in names:
        return "same_title", names[title]
    # Prefer the longest matching family and avoid matching fragments of words.
    tokens = title.split()
    hits = set()
    for start in range(len(tokens)):
        for end in range(min(start+8, len(tokens)), start, -1):
            phrase = " ".join(tokens[start:end])
            if phrase in names and phrase not in {"cross", "bias", "variance", "median", "momentum"}:
                hits.add(names[phrase])
                break
    if hits:
        return "family_review", "|".join(sorted(hits))
    if row["components"]:
        return "components_only", row["components"]
    if row["related"]:
        return "related_only", row["related"]
    return "unresolved", ""


def refresh(archive):
    functions = registry()
    names = {norm(f): f for f in functions}
    names.update(ALIASES)
    ports, reviews = pinned(), load_reviews()
    citations = defaultdict(set)
    for name, entry in functions.items():
        for link in entry["provenance"]["sources"]:
            for token in TV.findall(link):
                citations[token].add(name)
    with TRIAL.open() as stream:
        trials = {r["id"]: r for r in map(json.loads, stream)}
    with sqlite3.connect(archive.resolve().as_uri()+"?mode=ro", uri=True) as db:
        records = {}
        for key, rev, code in db.execute("""
            SELECT s.id,v.version_id,v.source_code FROM scripts s JOIN script_versions v
            ON s.id=v.script_id AND s.canonical_version=v.version_id WHERE s.kind='indicator'
        """):
            records[key] = rev, digest(code), "Mozilla Public License" in code
    seen, queued, groups, rows = set(), set(), {}, []
    counts, coverage = Counter(), defaultdict(Counter)
    with open_inventory() as stream:
        for row in map(json.loads, stream):
            key = row["id"]
            rev, sha, header = records[key]
            trial = trials[key]
            if (key in seen or (rev, sha) != (row["version_id"], row["actual_sha256"])
                    or (rev, sha) != (trial["revision"], trial["sha256"])):
                raise ValueError(f"Duplicate or stale source {key}")
            seen.add(key)
            status, matches = classify(row, ports, reviews, names, citations)
            matched = set(filter(None, matches.split("|")))
            if matched - functions.keys():
                raise ValueError(f"Unknown comparison target {matched - functions.keys()}")
            if key in reviews and (
                    status != reviews[key]["decision"] or status not in {"next", "later", "compose", "variant"}
                    or (str(rev), sha) != (reviews[key]["revision"], reviews[key]["sha256"])):
                raise ValueError(f"Refresh review {key}")
            eligible = (row["timing"] != "hold" and row["quality_status"] == "candidate"
                        and row["ohlcv_only"] and row["selection_match"]
                        and row["reuse"] == "notice_review" and row["license"] == "MPL-2.0"
                        and header and trial["status"] == "consistent" and trial.get("omitted") == 0)
            eligible = eligible and bool({"value", "alert", "marker"} & trial.get("kinds", {}).keys())
            if status in ("next", "later"):
                target = reviews[key]["target"]
                if target in functions or target in queued or not eligible:
                    raise ValueError(f"Review required before scheduling {key}")
                queued.add(target)
            leader = ""
            action = status if key in reviews else "none"
            if eligible and status in {"unresolved", "components_only", "related_only"}:
                group = row["projection"] or row["structure_hash"]
                action = "review_group" if group in groups else "review"
                leader = groups.setdefault(group, key)
            counts[status] += 1
            for f in matched:
                coverage[f][status] += 1
            # Neutralize spreadsheet formulas in untrusted local archive titles.
            title = " ".join((row["name"] or "").split())
            if title.startswith(("=", "+", "-", "@")):
                title = "'" + title
            rows.append([key, rev, status, action, title, matches, leader,
                         row["timing"], row["reuse"], trial["status"],
                         trial.get("omitted"), row["structure_hash_leader"], row["projection_leader"]])
    if seen != records.keys() or seen != trials.keys() or (ports.keys() | reviews.keys()) - seen:
        raise ValueError("Archive coverage mismatch")
    with (LOCAL/"overlap.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("id revision status action title bamboo_matches review_leader "
                         "timing rights compiler omitted structure_leader plot_leader").split())
        writer.writerows(sorted(rows))
    columns = sorted(counts)
    with (LOCAL/"overlap_by_function.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["function", *columns])
        for name in sorted(functions):
            writer.writerow([name, *(coverage[name][c] for c in columns)])
    print("Queue:", Counter(row[3] for row in rows))
    print(len(seen), len(functions), dict(sorted(counts.items())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    refresh(parser.parse_args().archive)
