"""Offline screening of a read-only Pine archive. Never execute archive code."""

import argparse
import ast
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = HERE / "local"


def open_inventory():
    """Prefer a fresh local scan and support a compressed frozen snapshot."""
    path = LOCAL / "inventory.jsonl"
    if path.exists():
        return path.open(encoding="utf-8")
    return gzip.open(LOCAL / "inventory.jsonl.gz", "rt", encoding="utf-8")


SQL = """
SELECT s.id, v.version_id, v.origin, v.name, v.source_hash, v.source_code,
 v.url AS archive_url, v.license AS archive_license, l.source_sha256, l.preparation,
 m.url, m.author, m.license, m.license_source, m.metadata_findings,
 t.pine_version_detected AS pine_version, t.technical_status, t.compile_status,
 t.uses_external_library, t.library_imports, t.source_lines,
 a.input_parameters, a.outputs, a.indicators_used, a.primary_category,
 a.algorithm_family, a.warmup_bars, a.multi_timeframe, a.signal_count,
 r.repainting_risk, r.lookahead_risk, r.multi_timeframe_risk, r.recursive_risk,
 r.future_leak_detected, r.intrabar_dependency, r.synthetic_candles,
 g.logic_hash, g.variant_hash, g.structure_hash,
 e.bamboo_ta_function, e.c_engine_compatible, e.conversion_blockers,
 e.required_market_data, e.required_timeframes, e.ohlcv_only, e.vectorizable,
 e.convertibility_score, sc.quality_status, sc.research_value_score
FROM scripts s JOIN script_versions v ON s.canonical_version=v.version_id AND v.script_id=s.id
JOIN selection l ON l.script_id=s.id AND l.version_id=v.version_id
JOIN quality_metadata m ON m.script_id=s.id
JOIN quality_technical t ON t.script_id=s.id
JOIN quality_semantics a ON a.script_id=s.id
JOIN quality_risk r ON r.script_id=s.id
JOIN quality_groups g ON g.script_id=s.id
JOIN quality_environment e ON e.script_id=s.id
JOIN quality_scores sc ON sc.script_id=s.id
WHERE s.kind='indicator' ORDER BY s.id
"""

# Explicit components. A match never certifies the entire output series.
CALLS = dict(line.split() for line in """
sma simple_moving_average
ema exponential_moving_average
rma wilders_moving_average
wma weighted_moving_average
hma hull_moving_average
alma arnaud_legoux_moving_average
vwma volume_weighted_moving_average
swma symmetric_weighted_moving_average
atr average_true_range
tr true_range
dmi directional_movement
adx average_directional_index
cci commodity_channel_index
cmo chande_momentum_oscillator
mfi money_flow_index
rsi relative_strength_index
macd moving_average_convergence_divergence
stoch stochastics_oscillator
vwap volume_weighted_average_price
mom momentum
roc rate_of_change
stdev st_dev
variance variance
median median
percentile_linear_interpolation quantile
dev mean_absolute_deviation
supertrend supertrend
bb bollinger_bands
kc keltner_channel
sar parabolic_sar
wpr williams_r
obv on_balance_volume
accdist accumulation_distribution_index
tsi true_strength_index
pvt price_volume_trend
pvi positive_volume_index
nvi negative_volume_index
cog center_of_gravity
trima triangular_moving_average
cross cross
crossover first_crossed_above_second
crossunder first_crossed_below_second
""".strip().splitlines())
# Research targets and related components, not aliases.
GAPS = {
    "valuewhen": ("value_at_occurrence", ""),
    "barssince": ("bars_since_event", ""),
    "rci": ("rank_correlation_index", ""),
    "wvad": ("williams_variable_accumulation_distribution", ""),
    "iii": ("intraday_intensity_index", ""),
    "pivothigh": ("confirmed_pivots", "double_macd_x"),
    "pivotlow": ("confirmed_pivots", "double_macd_x"),
    "linreg": ("linear_regression_endpoint", "least_squares_moving_average"),
    "correlation": ("rolling_correlation", "correlation_trend_indicator"),
    "percentrank": ("percentile_rank", "price_volume_stochastic_divergence"),
    "percentile_nearest_rank": ("nearest_rank_percentile", "quantile"),
    "pivot_point_levels": ("session_pivot_levels", "pivot_point_supertrend"),
    "range": ("rolling_range", "donchian_channel"),
    "mode": ("rolling_mode", ""),
    "wad": ("williams_accumulation_distribution", "accumulation_distribution_index"),
    "bbw": ("bollinger_bandwidth", "bollinger_bands"),
    "kcw": ("keltner_width", "keltner_channel"),
    "highestbars": ("bars_since_extreme", "aroon"),
    "lowestbars": ("bars_since_extreme", "aroon"),
    "highest": ("rolling_extremes", "donchian_channel"),
    "lowest": ("rolling_extremes", "donchian_channel"),
}
THEMES = {
    "choppiness": r"\bchoppiness\b",
    "money_flow": r"\bmoney flow\b",
    "relative_strength": r"\brelative strength\b",
    "chaikin_oscillator": r"\bchaikin oscillator\b",
    "connors_rsi": r"\bconnors ?rsi\b",
    "detrended_price": r"\bdetrended price\b",
    "elder_impulse": r"\belder impulse\b",
    "ehlers": r"\behlers\b",
    "garman_klass": r"\bgarman klass\b",
    "historical_volatility": r"\bhistorical volatility\b",
    "hurst_exponent": r"\bhurst exponent\b",
    "ichimoku": r"\bichimoku\b",
    "kaufman": r"\bkaufman\b",
    "keltner": r"\bkeltner\b",
    "klinger": r"\bklinger\b",
    "laguerre": r"\blaguerre\b",
    "mcginley": r"\bmcginley\b",
    "nadaraya_watson": r"\bnadaraya watson\b",
    "parkinson_volatility": r"\bparkinson\b",
    "price_action": r"\bprice action\b",
    "relative_strength_comparison": r"\brelative strength comparison\b",
    "renko": r"\brenko\b",
    "schaff": r"\bschaff\b",
    "stochastic_rsi": r"\bstoch(?:astic)? ?rsi\b",
    "ulcer_index": r"\bulcer index\b",
    "volume_oscillator": r"\bvolume oscillator\b",
    "volume_weighted": r"\bvolume weighted\b",
    "wavetrend": r"\bwave ?trend\b",
    "yang_zhang": r"\byang zhang\b",
    "z_score": r"\bz ?score\b",
    "linear_regression_channel": r"\b(?:linear regression|linreg|regression) (?:channel|bands?)\b",
    "fractal_dimension": r"\bfractal dimension",
    "fractals": r"\b(?:williams )?fractals?\b(?! dimension)",
    "fractal_divergence": r"\b(?:fractal.*divergence|divergence.*fractal)",
    "rational_quadratic_kernel": r"rational quadratic",
    "gaussian_standard_deviation": r"gaussian (?:std|standard deviation)",
    "adaptive_trend_levels": r"adaptive trend (?:levels|flow)",
    "kronos_probability": r"kronos",
    "chandelier_exit": r"\bchandelier exit\b",
    "squeeze_momentum": r"\bsqueeze momentum\b",
    "anchored_vwap": r"\banchored vwap\b",
    "volume_delta": r"\bvolume delta\b",
    "fair_value_gap": r"\b(?:fair value gaps?|fvg)\b",
    "order_blocks": r"\border blocks?\b",
    "market_structure": r"\bmarket structure\b",
    "zigzag": r"\bzig ?zag\b",
    "volume_profile": r"\bvolume profile\b",
    "kalman_filter": r"\bkalman\b",
    "hilo_activator": r"\bhilo activator\b",
    "chaikin_volatility": r"\bchaikin volatility\b",
    "delta_rsi": r"\bdelta rsi\b",
    "relative_vigor": r"\brelative vigor\b",
    "donchian": r"\bdonchian\b",
    "vortex": r"\bvortex\b",
    "fisher": r"\bfisher transform\b",
}
MASK = re.compile(r"""//[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""")
TOKEN = re.compile(r"[a-zA-Z_]\w*(?:\.\w+)*|\d+(?:\.\d+)?|:=|==|!=|>=|<=|=>|[^\s]")
ASSIGN = re.compile(r"^(?:(?:float|int|bool|color|string)\s+)?([a-zA-Z_]\w*)\s*=(?![=>])\s*(.+)")
PLOT = re.compile(r"^(?:\w+\s*=\s*)?plot\s*\(\s*(?:series\s*=\s*)?(.+)")
BARS = re.compile(r"\b(?:open|high|low|close|volume|hl2|hlc3|ohlc4|hlcc4|time|bar_index)\b")
WORD = re.compile(r"\b[a-zA-Z_]\w*\b")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm(text):
    return " ".join(re.findall("[a-z0-9]+", (text or "").lower()))


def registry():
    records = json.loads((ROOT / "tests/baselines/indicator_baseline_manifest.json").read_text())["indicators"]
    exports = set()
    for path in (ROOT / "bamboo_ta").glob("*/__init__.py"):
        for node in ast.parse(path.read_text()).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "__all__" for t in node.targets):
                exports.update(ast.literal_eval(node.value))
    exports.discard("IndicatorMixin")  # Public class, outside the calculation registry.
    if set(records) != exports:
        raise ValueError(f"Unverified exports: {sorted(set(records) ^ exports)}")
    if (set(CALLS.values()) | {f for _, f in GAPS.values() if f}) - set(records):
        raise ValueError("Invalid component map")
    return records


def first_arg(expr):
    depth = 0
    for i, char in enumerate(expr):
        if not depth and char in ",)":
            return expr[:i].strip()
        depth += (char == "(") - (char == ")")
    return ""


def projection(clean):
    """Trace simple plot expressions through unambiguous single assignments."""
    defs, plots = {}, []
    complex_flow = False
    for line in clean.splitlines():
        if not line.strip():
            continue
        if line[0].isspace() or re.search(r":=|=>|\b(?:var|varip|if|for|switch|while|import)\b", line):
            complex_flow = True
        match = PLOT.match(line)
        if match:
            plots.append(first_arg(match[1]))
        elif m := ASSIGN.match(line):
            if m[1] in defs:
                complex_flow = True
            defs[m[1]] = m[2]
    if complex_flow or not plots or not all(plots):
        return "", ""
    expanded = []
    for expr in plots:
        for _ in range(12):
            if len(expr) > 4096:
                return "", ""
            nxt = WORD.sub(lambda x: "(" + defs[x[0]] + ")" if x[0] in defs else x[0], expr)
            if nxt == expr:
                break
            expr = nxt
        else:
            return "", ""
        expanded.append("".join(TOKEN.findall(expr)))
    single = expanded[0] if len(plots) == 1 else ""
    direct = re.fullmatch(r"\(*?(?:ta\.)?(\w+)\((?:open|high|low|close|hl2|hlc3|ohlc4|volume),\d+\)\)*", single)
    return digest("\n".join(expanded)), direct[1] if direct else ""


def rights(row):
    lic = row["license"]
    if not lic or not row["url"]:
        return "missing"
    if row["archive_license"] and row["archive_license"] != lic:
        return "conflict"
    if lic in ("MIT", "MPL-2.0", "CC-BY-4.0", "CC-BY-SA-4.0"):
        return "notice_review"
    return "restricted_review"


def analyse(row, registry_names):
    code = row.pop("source_code")
    row["actual_sha256"] = digest(code)
    row["source_verified"] = row["actual_sha256"] == row["source_hash"]
    row["selection_match"] = row["actual_sha256"] == row["source_sha256"]
    clean = MASK.sub(lambda m: "" if m[0].startswith("//") else '""', code)
    row["bars"] = "|".join(sorted(set(BARS.findall(clean))))
    row["projection"], direct = projection(clean)
    title = norm(row["name"])
    title_hits = {f for text, f in registry_names.items() if f" {text} " in f" {title} "}
    tokens = {x.lower() for x in json.loads(row["indicators_used"])}
    tokens.update(re.findall(r"\bta\.(\w+)", clean))
    calls = set(json.loads(row["bamboo_ta_function"]))
    calls.update(CALLS[t] for t in tokens if t in CALLS)
    if direct in CALLS:
        calls.add(CALLS[direct])
    related = {GAPS[t][1] for t in tokens if t in GAPS and GAPS[t][1]}
    gaps = {GAPS[t][0] for t in tokens if t in GAPS}
    themes = {key for key, pattern in THEMES.items() if re.search(pattern, title)}
    if "non anchored vwap" in title:
        themes.discard("anchored_vwap")
    row["title_hits"] = "|".join(sorted(title_hits))
    row["components"] = "|".join(sorted(calls))
    row["related"] = "|".join(sorted(related))
    row["tokens"] = "|".join(sorted(tokens))
    row["gap_calls"] = "|".join(sorted(gaps))
    row["theme"] = "|".join(sorted(themes))
    row["direct"] = direct
    # Group comparable calculation tasks even if chart decorations differ.
    # This coarse key is only a way to distribute review work.
    output_kinds = sorted({item["kind"] for item in json.loads(row["outputs"])})
    row["semantic_key"] = digest(json.dumps([
        row["algorithm_family"], row["tokens"], row["bars"], output_kinds,
        row["theme"], row["required_market_data"], row["multi_timeframe"],
    ]))
    row["backplot"] = bool(re.search(r"\boffset\s*=\s*-", clean))
    row["stateful"] = bool(re.search(r"\bvar(?:ip)?\b|:=|\b(?:valuewhen|barssince)\s*\(", clean))
    row["other_context"] = bool(re.search(r"\b(?:request\.|security\s*\(|barstate\.is(?:last|realtime))", clean))
    row["reuse"] = rights(row)
    blockers = set(json.loads(row["conversion_blockers"]))
    row["negative_offset"] = bool(re.search(r"\boffset\s*=\s*-\s*[1-9]", clean))
    risks = [k for k in ("lookahead_risk", "repainting_risk", "multi_timeframe_risk",
                         "recursive_risk") if row[k] != "not_flagged"]
    risks.extend(k for k in ("intrabar_dependency", "synthetic_candles", "negative_offset",
                             "backplot", "other_context", "stateful", "future_leak_detected", "uses_external_library") if row[k])
    row["warnings"] = "|".join(risks)
    blocked = (not row["source_verified"] or row["quality_status"] == "quarantine"
               or row["technical_status"] == "quarantine")
    if blocked:
        group = "H"
    elif "drawing_only" in blockers and not row["signal_count"] and not tokens:
        group = "G"
    elif direct in CALLS and not gaps and calls == {CALLS[direct]} and not row["signal_count"]:
        group = "A" if title == norm(CALLS[direct]) else "B"
    elif title in registry_names and not gaps:
        group = "C"
    elif gaps or (title_hits and (calls or themes)):
        group = "E"
    elif len(calls) > 1:
        group = "D"
    elif title_hits or calls:
        group = "E"
    else:
        group = "F"
    row["class"] = group
    row["rights_flag"] = "I" if row["reuse"] != "notice_review" else "review"
    high = (row["lookahead_risk"] != "not_flagged" or row["repainting_risk"] == "high"
            or row["multi_timeframe_risk"] == "high" or row["intrabar_dependency"]
            or row["synthetic_candles"] or row["negative_offset"] or row["future_leak_detected"])
    row["timing"] = "hold" if high else "review" if risks else "unflagged"
    engine = row["c_engine_compatible"]
    row["score"] = (round(0.3 * row["convertibility_score"] + 0.2 * row["research_value_score"])
                    + 15 * (engine == "candidate") + 10 * (row["ohlcv_only"] == 1)
                    + 10 * (row["vectorizable"] == "candidate") + 10 * (not risks)
                    + 5 * (row["quality_status"] == "candidate"))
    distinctive = gaps - {"rolling_extremes", "linear_regression_endpoint", "bollinger_bandwidth"}
    research_themes = themes & {
        "linear_regression_channel", "fractals", "fractal_dimension", "fractal_divergence",
        "rational_quadratic_kernel", "adaptive_trend_levels", "gaussian_standard_deviation",
        "chandelier_exit", "kalman_filter", "anchored_vwap", "historical_volatility",
        "garman_klass", "parkinson_volatility", "connors_rsi", "yang_zhang", "hurst_exponent",
    }
    if group in "GH" or engine == "blocked" or high or not row["selection_match"] or row["reuse"] != "notice_review":
        tier = "hold"
    elif group in "ABC":
        tier = "existing_review"
    elif (row["score"] >= 80 and engine == "candidate" and row["ohlcv_only"]
          and not risks and row["quality_status"] == "candidate"
          and row["technical_status"] == "pass" and row["author"] and row["url"]
          and row["selection_match"] and (research_themes or distinctive) and group in "EF"):
        tier = "P1"
    elif row["score"] >= 60 and engine in ("candidate", "partial"):
        tier = "P2"
    else:
        tier = "P3"
    row["priority"] = tier
    return row


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(path):
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    records = registry()
    names = {norm(f): f for f in records}
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        expected = {r[0] for r in db.execute("SELECT id FROM scripts WHERE kind='indicator'")}
        rows = [analyse(dict(r), names) for r in db.execute(SQL)]
    if not expected or len(rows) != len(expected) or {r["id"] for r in rows} != expected:
        raise ValueError("Missing or repeated canonical indicators")
    rank = {"P1": 0, "P2": 1, "P3": 2, "existing_review": 3, "hold": 4}
    rows.sort(key=lambda r: (rank[r["priority"]], -r["score"], r["id"]))
    families = defaultdict(list)
    matches = defaultdict(list)
    seen = {}
    for i, row in enumerate(rows, 1):
        row["rank"] = i
        for key in ("actual_sha256", "logic_hash", "variant_hash", "structure_hash", "semantic_key", "projection"):
            h = row[key]
            row[key + "_leader"] = seen.setdefault((key, h), row["id"]) if h else None
        for key in ("theme", "gap_calls"):
            for name in filter(None, row[key].split("|")):
                families[key, name].append(row)
        for key in ("components", "related", "title_hits"):
            for f in filter(None, row[key].split("|")):
                if f not in records:
                    raise ValueError(f"Unknown function {f}")
                matches[f, key].append(row["id"])
    write(HERE / "coverage.csv", [
        dict(function=f, **{k: len(matches[f, k]) for k in ("components", "related", "title_hits")})
        for f in sorted(records)])
    report = []
    for (basis, name), items in sorted(families.items()):
        counts = Counter(r["priority"] for r in items)
        report.append(dict(target=name, evidence=basis, scripts=len(items),
                           structures=len({r["structure_hash"] for r in items}),
                           **{key: counts[key] for key in rank},
                           examples="|".join(str(r["id"]) for r in items[:3])))
    report.sort(key=lambda r: (-r["P1"], -r["P2"], r["target"]))
    write(HERE / "targets.csv", report)
    # No Pine code, source titles, author names, URLs or user input in public files.
    public = ("id", "pine_version", "quality_status", "class", "rights_flag", "timing", "priority", "score", "rank",
              "reuse", "selection_match", "ohlcv_only", "vectorizable", "c_engine_compatible",
              "warnings", "theme", "gap_calls", "components", "related", "title_hits",
              "logic_hash_leader", "variant_hash_leader", "structure_hash_leader", "semantic_key_leader", "projection_leader")
    write(HERE / "screening.csv", [{k: r[k] for k in public} for r in rows])
    with (LOCAL / "inventory.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    stats = dict(count=len(rows), registry=len(records),
                 input_digest=digest(json.dumps(sorted((r["id"], r["actual_sha256"]) for r in rows))))
    for key in ("class", "reuse", "timing", "priority", "license", "pine_version", "quality_status",
                "source_verified", "selection_match", "c_engine_compatible", "vectorizable",
                "lookahead_risk", "repainting_risk", "technical_status", "compile_status"):
        stats[key] = dict(Counter(str(r[key]) for r in rows))
    for k in ("actual_sha256", "logic_hash", "variant_hash", "structure_hash", "semantic_key", "projection"):
        counts = Counter(r[k] for r in rows if r[k])
        stats[k] = dict(covered=sum(counts.values()), unique=len(counts),
                        repeated_groups=sum(v > 1 for v in counts.values()),
                        repeated_members=sum(v for v in counts.values() if v > 1))
    (HERE / "summary.json").write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n")
    print(stats["priority"], stats["source_verified"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    run(parser.parse_args().archive)
