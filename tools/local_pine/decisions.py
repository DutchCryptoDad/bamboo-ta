"""Adjudicate fixed, reviewed probes without altering their raw measurements."""

from collections import Counter


def explained_probe(case, route, key, metric, engine):
    formula = case["formula"].get("outputs", {}).get(key, {})
    if formula.get("status") != "MATCH" or not metric.get("differences"):
        return None
    if route == "bamboo":
        legacy = case.get("bamboo_legacy", {}).get("outputs", {}).get(key, {})
        if (
            key in {"ema", "macd", "signal", "hist"}
            and legacy.get("status") == "MATCH"
            and metric["reference_first"] == 0
            and metric["actual_first"] == formula["reference_first"]
            and metric["nan_differences"] == metric["actual_first"]
        ):
            return "LEGACY_SEED"
    if route != "pinets" or engine != "0.13.2":
        return None
    diagnosis = case.get("diagnostics", {}).get(key, {})
    if not diagnosis.get("reproduced") or metric["differences"] != 1:
        return None
    observed = (
        metric["first_difference"],
        metric["reference_first"],
        metric["actual_first"],
        metric["nan_differences"],
    )
    if key == "strict_tr" and observed == (0, 0, 1, 1):
        return "PINETS_FIRST_RANGE"
    if key == "basis" and observed in ((4, 5, 4, 1), (13, 14, 13, 1)):
        return "PINETS_KELTNER_WARMUP"
    if (
        key == "cross"
        and observed == (3, 0, 0, 0)
        and metric["expected"] == "1.0"
        and metric["actual"] == "0"
    ):
        return "PINETS_EQUALITY_CROSS"
    return None


def squeeze_exception(study, engine):
    if engine != "0.13.2" or study.get("mathematical") != "PASS" or not study.get("markets"):
        return False
    for market in study["markets"].values():
        if (
            market["timing"]["status"] != "PASS"
            or not market.get("diagnostic", {}).get("reproduced")
            or not market.get("regression")
            or not market.get("external")
        ):
            return False
        if any(m["status"] == "FAIL" for m in market["regression"].values()):
            return False
        failed = {k for k, m in market["external"].items() if m["status"] == "FAIL"}
        if failed not in ({"squeeze_on", "squeeze_neutral"}, {"squeeze_off", "squeeze_neutral"}):
            return False
        if any(market["external"][k]["positions"] != [19] for k in failed):
            return False
    return True


def adjudicate(report):
    """Keep unknown mismatches blocking and insufficient evidence open."""
    engine = report.get("pinets")
    decisions = Counter()
    statuses = set()
    for case in report["checks"].values():
        if not case["graph_equal"] or case["omitted"] or case["timing"]["status"] != "PASS":
            statuses.add("FAIL")
            decisions["COMPILER_CONTRACT_FAILURE"] += 1
        for route in ("formula", "bamboo", "bamboo_legacy", "pinets"):
            if route not in case:
                continue
            raw = case[route]
            state = raw["status"]
            if state == "FAIL":
                failures = {
                    k: m for k, m in raw.get("outputs", {}).items() if m["status"] == "FAIL"
                }
                resolved = bool(failures)
                for key, metric in failures.items():
                    reason = explained_probe(case, route, key, metric, engine)
                    if reason is None:
                        resolved = False
                        reason = (
                            "FORMULA_FAILURE" if route == "formula" else "UNRESOLVED_DIFFERENCE"
                        )
                    metric["decision"] = reason
                    decisions[reason] += 1
                if resolved:
                    state = (
                        "OPEN"
                        if any(
                            m["status"] not in ("MATCH", "FAIL") for m in raw["outputs"].values()
                        )
                        else "EXPLAINED"
                    )
            raw["decision"] = state
            statuses.add(state)
    for sid, study in report["archive"].items():
        state = study["status"]
        if sid == "56992" and state == "FAIL" and squeeze_exception(study, engine):
            study["explanation"] = "PINETS_SQUEEZE_FIRST_RANGE"
            decisions[study["explanation"]] += 1
            state = "OPEN"  # External precision is still unconfirmed.
        study["decision"] = state
        statuses.add(state)
    report["decisions"] = dict(decisions)
    if not report["mutations"] or not all(report["mutations"].values()):
        return "FAIL"
    statuses.update(item["status"] for item in report["routes"].values())
    if not report["archive"] or not report["checks"] or not report["routes"]:
        statuses.add("OPEN")
    if "FAIL" in statuses:
        return "FAIL"
    return "PASS" if statuses <= {"PASS", "EXPLAINED"} else "OPEN"


def formula_coverage(checks):
    """Measure independent scalar coverage separately from external verification."""
    required = {
        f"{market}-{suffix}"
        for market in ("synthetic", "wave", "active", "btc")
        for suffix in ("5", "14", "events")
    } | {"boundary", "missing", "distribution"}
    covered, unresolved = {}, sorted(required.difference(checks))
    failed = False
    matches = 0
    for name, case in checks.items():
        outputs = case["formula"].get("outputs", {})
        if (
            not outputs
            or case["formula"]["status"] == "FAIL"
            or not case["graph_equal"]
            or case["omitted"]
        ):
            failed = True
        if case["timing"]["status"] != "PASS":
            failed = True
        for key, metric in outputs.items():
            state = metric["status"]
            if state == "MATCH":
                matches += 1
                continue
            label = f"{name}.{key}"
            if state == "FAIL" or metric["differences"] or metric["nan_differences"]:
                failed = True
                unresolved.append(label)
                continue
            twin_name = name.replace("wave-", "active-", 1)
            twin = checks.get(twin_name, {})
            other = twin.get("formula", {}).get("outputs", {}).get(key, {})
            expected = "NO_OVERLAP" if key == "held" else "NO_TRANSITION"
            if (
                name.startswith("wave-")
                and key
                in {"held", "buy", "sell", "entry", "shade", "cross", "crossover", "crossunder"}
                and state == expected
                and case["source_sha256"] == twin.get("source_sha256")
                and case["input_sha256"] != twin.get("input_sha256")
                and twin.get("formula", {}).get("status") == "PASS"
                and other.get("status") == "MATCH"
                and other["compared"] > 1
                and (key == "held" or other["exact"])
            ):
                covered[label] = f"{twin_name}.{key}"
            else:
                unresolved.append(label)
    return dict(
        status="FAIL" if failed else "OPEN" if unresolved else "PASS",
        matches=matches,
        covered_by=covered,
        unresolved=unresolved,
    )
