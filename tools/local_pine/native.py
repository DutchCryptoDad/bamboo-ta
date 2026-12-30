"""Fixed Pine v6 probes and strict TradingView export contracts for local review."""

import csv
import hashlib
import math
from statistics import fmean
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from tools import validate_pine as pine
from .parser import ARITY
from .extensions import TUPLES
from .verification import digest, emitted
from .verification_cases import EVENTS, GAPS, ORDER, PREFIX, study

tv = pine.tv
ROOT = tv.ROOT / "projects/native-tradingview-compiler-verification"
ENGINE = tv.ROOT / ".pine-env/node_modules/pinets"
GAP = [1, 2, 3, 4, 5, 3, 6, 7]
EDGE = [5, 5, 5, 7, 7, 4, 3, 3, 5, 6, 4, 6, 6, 5, 5, 5]
SIGNALS = (
    PREFIX
    + """var float held = na
if close > open and close[1] <= open[1]
    held := close
plot(held, title="held")
plot(ta.crossover(close, open) ? 1 : 0, title="buy")
plot(ta.crossunder(close, open) ? 1 : 0, title="sell")
plot(ta.cross(close, open) ? 1 : 0, title="cross")
plot(ta.pivothigh(close, 2, 2), title="pivothigh")
plot(ta.pivotlow(close, 2, 2), title="pivotlow")
plot(close[3], title="history")
plot(nz(close[3], -1), title="fallback")
"""
)
FUTURE = (
    PREFIX
    + """up = ta.crossover(close, open)
plot(ta.variance(close, 5), title="variance")
plot(ta.percentile_nearest_rank(close, 5, 90), title="nearest")
plot(ta.percentile_linear_interpolation(close, 5, 90), title="linear")
plot(ta.valuewhen(up, close, 0), title="valuewhen")
plot(ta.barssince(up), title="barssince")
"""
)
SYNTHETIC = (
    PREFIX
    + """[m, s, h] = ta.macd(close, 12, 26, 9)
plot(ta.ema(close, 5), title="ema")
plot(ta.highest(close, 5), title="highest")
plot(ta.lowest(close, 5), title="lowest")
plot(ta.stoch(close, close, close, 5), title="stoch")
plot(ta.rsi(close, 5), title="rsi")
plot(ta.stdev(close, 5), title="stdev")
plot(m, title="macd")
plot(s, title="signal")
plot(h, title="hist")
"""
)
SQUEEZE = """
band = 2.0 * ta.stdev(close, 20)
width = 1.5 * ta.sma(ta.tr, 20)
plot(band < width ? 1 : 0, title="squeeze_on")
plot(band > width ? 1 : 0, title="squeeze_off")
"""
CASES = {
    "synthetic": SYNTHETIC,
    "market5": study(5),
    "market14": study(14) + SQUEEZE,
    "gaps": GAPS,
    "events": SIGNALS,
    "future": FUTURE,
}
PATTERNS = {
    "gaps": GAP,
    "events": EDGE,
    "synthetic": [1, 2, 3, 4, 5, 6, 6, 6, 6, 6, 6, 5, 4, 3, 2, 1, 100, 200, 100, 200],
}
EXACT = EVENTS | {"squeeze_on", "squeeze_off", "pivothigh", "pivotlow", "barssince"}
CALIBRATION = 1.23456789012345
FUNCTIONS = {k: "ta." + k for k in ORDER}
FUNCTIONS.update({k: "math." + k for k in "abs sqrt log floor ceil exp avg max min".split()})
FUNCTIONS.update(dict.fromkeys(("middle", "upper", "lower"), "ta.bb"))
FUNCTIONS.update(dict.fromkeys(("basis", "top", "bottom"), "ta.kc"))
FUNCTIONS.update(dict.fromkeys(("macd", "signal", "hist"), "ta.macd"))
FUNCTIONS.update(
    squeeze_on="Squeeze",
    squeeze_off="Squeeze",
    strict_tr="ta.tr",
    tr="ta.tr(true)",
    fallback="nz",
    missing="na",
    history="history",
    held="var / :=",
    buy="ta.crossover",
    sell="ta.crossunder",
    hl2="hl2",
    hlc3="hlc3",
    ohlc4="ohlc4",
    variance="ta.variance",
    nearest="ta.percentile_nearest_rank",
    linear="ta.percentile_linear_interpolation",
    valuewhen="ta.valuewhen",
    barssince="ta.barssince",
)


def labels(case):
    return (
        re.findall(r'title="(\w+)"', CASES[case])
        if case != "gaps"
        else ["sma", "ema", "rma", "wma", "stdev", "rsi"]
    )


def market_subset(case, extra):
    """The short export ends at abs. Never substitute volume for a missing VWMA input."""
    if case not in ("market5", "market14"):
        raise ValueError("Expected a market study")
    keys = labels(case)
    prefix = keys[: keys.index("abs") + 1]
    keep = (set(keys) - set(prefix)) | {"ema", "strict_tr"} if extra else set(prefix) - {"vwma"}
    return "".join(
        line
        for line in CASES[case].splitlines(keepends=True)
        if not line.startswith("plot(") or any(f'"{key}"' in line for key in keep)
    )


EXTRAS = {case + "_extra": market_subset(case, True) for case in ("market5", "market14")}
CASES.update(EXTRAS)


def source(case):
    """Wrap the same expressions in a chart-only input and identity envelope."""
    code = CASES[case].removeprefix(PREFIX)
    if case in PATTERNS:
        values = PATTERNS[case]
        expr = "".join(f"i == {i} ? {v}.0 : " for i, v in enumerate(values[:-1]))
        code = f"i = bar_index % {len(values)}\nprobe = {expr}{values[-1]}.0\n" + re.sub(
            r"\bopen(?:\[1\])?", "5.0", re.sub(r"\bclose\b", "probe", code)
        )
        code += 'plot(probe, title="input")\n'
    for name in labels(case) + ["input"]:
        code = code.replace(f'"{name}"', f'"BTA_{name}"')
    header = (
        '//@version=6\nindicator("Bamboo TA '
        + case.removesuffix("_extra")
        + '", precision=14, calc_bars_count=1001)\n'
    )
    body = (
        header
        + code
        + f"""plot(bar_index, title="BTA_index")
plot(time, title="BTA_time")
plot(barstate.isconfirmed ? 1 : 0, title="BTA_closed")
plot(volume, title="BTA_volume")
plot({CALIBRATION}, title="BTA_precision")
"""
    )
    token = hashlib.sha256(body.encode()).hexdigest()[:16]
    return body + f'plot(1, title="BTA_{case}_{token}")\n'


def inventory():
    supported = (
        set(ARITY)
        | set(TUPLES)
        | {
            "ta.stoch",
            "ta.vwma",
            "ta.roc",
            "ta.mom",
            "ta.hma",
            "ta.percentrank",
            "ta.pivothigh",
            "ta.pivotlow",
            "request.security",
        }
    )
    return {
        f: [f"{c}.{k}" for c in CASES for k in labels(c) if FUNCTIONS[k] == f]
        for f in sorted(supported | set(FUNCTIONS.values()))
    }


def read_case(path, case, interval):
    """Accept an untouched suite export, including the complete initial window."""
    # Volume is emitted explicitly so the chart needs no separate Volume study.
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        header = next(reader, [])
        header = [s.strip().split(": ")[-1] if "BTA_" in s else s.strip() for s in header]
        expected = re.findall(r'"(BTA_\w+)"', source(case))
        actual = [s for s in header if s.startswith("BTA_")]
        if sorted(actual) != sorted(expected):
            raise ValueError("Missing, duplicate or wrong suite columns")
        if any(s.lower() == "volume" for s in header):
            raise ValueError("Remove the chart Volume study before export")
        header[header.index("BTA_volume")] = "volume"
        with tempfile.TemporaryDirectory() as work:
            normalized = Path(work) / "bars.csv"
            with normalized.open("w", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(header)
                for row in reader:
                    if len(row) != len(header):
                        raise ValueError("Bad CSV width")
                    if row[header.index("BTA_index")].strip().lower() not in ("", "na", "nan"):
                        writer.writerow(row)
            frame = tv.read_export(normalized, interval)
    if len(frame) < 1001 or not np.array_equal(frame.BTA_index, np.arange(len(frame))):
        raise ValueError("Need 1001 consecutive bars starting at bar_index 0")
    if not np.array_equal(frame.BTA_time, frame.index.as_unit("ms").asi8):
        raise ValueError("Export Unix timestamps from a standard chart")
    if not frame.BTA_closed.iloc[:1000].eq(1).all() or not frame[expected[-1]].eq(1).all():
        raise ValueError("Unconfirmed history or bad suite marker")
    excluded = len(frame) - 1000
    frame = frame.iloc[:1000]
    bars = frame[tv.BARS].copy()
    inputs = prepare(bars, case)
    inputs.attrs["excluded_tail"] = excluded
    if case in PATTERNS:
        values = np.resize(PATTERNS[case], len(frame))
        if not np.array_equal(values, frame.BTA_input):
            raise ValueError("Unexpected synthetic sequence")
    precision = 12 if (frame.BTA_precision - CALIBRATION).abs().le(5e-13).all() else None
    reference = frame[["BTA_" + key for key in labels(case)]].copy()
    reference.columns = labels(case)
    return inputs, reference, precision


def prepare(bars, case):
    bars = bars.copy()
    if case in PATTERNS:
        values = np.resize(PATTERNS[case], len(bars))
        bars["close"] = values.astype(float)
        bars["open"] = bars.close if case == "gaps" else 5.0
        bars["high"] = bars[["open", "close"]].max(axis=1)
        bars["low"] = bars[["open", "close"]].min(axis=1)
    return bars


def metrics(reference, actual, precision):
    if not reference.columns.equals(actual.columns) or not reference.index.equals(actual.index):
        raise ValueError("Output schema or time index changed")
    result = {}
    for key in reference:
        row = tv.compare(
            reference[key], actual[key], profile="external", decimals=precision, exact=key in EXACT
        )
        positions = row.pop("positions")
        if positions:
            i = positions[0]
            row.update(
                first=i,
                time=str(reference.index[i]),
                expected=str(reference[key].iloc[i]),
                actual=str(actual[key].iloc[i]),
            )
        result[key] = row
    return result


def classify(a, b):
    if a == "MATCH":
        return {"MATCH": "BOTH_MATCH", "FAIL": "PINETS_DIFF"}.get(b, "COMPILER_MATCH")
    if a == "FAIL":
        return {"MATCH": "COMPILER_DIFF", "FAIL": "BOTH_DIFFER"}.get(b, "COMPILER_DIFF")
    return "OPEN"


def replay(case, bars, reference=None, precision=None, *, partial=False):
    """Run only authored expressions. CSV values never become executable source."""
    code = market_subset(case, False) if partial else CASES[case]
    columns = re.findall(r'title="(\w+)"', code) if partial else labels(case)
    report = dict(
        rows=len(bars),
        input_sha256=digest(bars),
        precision=precision,
        native=reference is not None,
        outputs={},
    )
    with tempfile.TemporaryDirectory() as work:
        plan, run, module = emitted(code, Path(work) / "module")
        actual = run(bars)
        if plan["omitted"] or list(actual) != columns:
            raise ValueError("Compiler dropped or reordered outputs")
        report.update(
            module_sha256=module,
            output_sha256=digest(actual),
            timing=tv.timing(
                run,
                bars,
                actual,
                [1, 3, 5, 14, 20, 26, 35, len(bars) // 2, len(bars) - 1],
                signals=EXACT,
            ),
        )
    engine = None
    if ENGINE.is_dir():
        try:
            engine = pine.execute(bars, "pinets", ENGINE, columns, code)[columns]
            report["pinets"] = pine.VERSIONS["pinets"]
            report["engine_comparison"] = metrics(engine, actual, None)
        except (ValueError, subprocess.SubprocessError, OSError) as exc:
            report["engine_error"] = type(exc).__name__
    if reference is not None:
        # Keep raw numerical failures visible even when precision is too low
        # to attribute them to an engine. Missing positions remain decisive.
        local = metrics(reference, actual, precision)
        other = metrics(reference, engine, precision) if engine is not None else {}
        for key, row in local.items():
            status = classify(row["status"], other.get(key, {}).get("status"))
            if precision is None and key not in EXACT and not row["nan_differences"]:
                status = "OPEN"
            report["outputs"][key] = dict(status=status, compiler=row, pinets=other.get(key))
    states = {v["status"] for v in report["outputs"].values()}
    report["status"] = (
        "FAIL"
        if report["timing"]["status"] != "PASS" or states & {"COMPILER_DIFF", "BOTH_DIFFER"}
        else "OPEN"
        if not states or "OPEN" in states
        else "MATCH"
    )
    return report


def deviation_diagnostic(close, reference, length):
    """Compare the second-moment identity without changing the centered implementation."""
    if not close.index.equals(reference.index):
        raise ValueError("Misaligned deviation reference")
    values = close.tolist()
    alternative = reference.astype(float).copy()
    alternative[:] = np.nan
    for end in range(length, len(values) + 1):
        window = values[end - length : end]
        variance = fmean(x * x for x in window) - fmean(window) ** 2
        if variance >= 0:
            alternative.iloc[end - 1] = math.sqrt(variance)
    comparison = tv.compare(reference, alternative, profile="mathematical", decimals=16)
    comparison["identical"] = int(reference.eq(alternative).sum())
    return comparison


def companion_windows(frame, bars, case):
    """Diagnose VWMA on identical timestamped windows only. No metadata inheritance."""
    length = {"market5": 5, "market14": 14}[case]
    shared = frame.index.intersection(bars.index)
    ohlc = ["open", "high", "low", "close"]
    aligned = bars.reindex(frame.index)
    equal = frame[ohlc].eq(aligned[ohlc]).all(axis=1)
    valid = equal.rolling(length).sum().eq(length)
    result = dict(
        status="OPEN",
        shared=len(shared),
        identical=int(equal.sum()),
        windows=int(valid.sum()),
        same_history=frame.index.equals(bars.index) and bool(equal.all()),
    )
    if valid.any():
        with tempfile.TemporaryDirectory() as work:
            _, run, _ = emitted(CASES[case], Path(work) / "companion")
            actual = run(bars).vwma.reindex(frame.index)
        result["vwma"] = metrics(
            frame.loc[valid, ["BTA_vwma"]].rename(columns={"BTA_vwma": "vwma"}),
            actual[valid].to_frame(),
            None,
        )["vwma"]
    return result


def partial_market(path, case, companions=None):
    """Diagnose the exact 31-plot truncation. Never admit it as a complete reference."""
    if case not in ("market5", "market14"):
        raise ValueError("Expected a market study")
    interval = "4h" if case == "market5" else "1D"
    expected = ["time", "open", "high", "low", "close"] + ["BTA_" + k for k in labels(case)[:31]]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, []) != expected:
            raise ValueError("Expected exactly the first 31 market plots")
        records = list(reader)
    if any(len(row) != len(expected) for row in records):
        raise ValueError("Inconsistent row width")
    start = next((i for i, row in enumerate(records) if row[-1]), len(records))
    if len(records) - start != 1001 or any(any(row[5:]) for row in records[:start]):
        raise ValueError("Cannot establish market start")
    # read_export requires finite OHLCV. The reduced program contains no
    # volume-dependent calculations and the final unconfirmed bar is discarded.
    if "volume" in market_subset(case, False) or "vwma" in market_subset(case, False):
        raise ValueError("Missing volume for this calculation")
    with tempfile.TemporaryDirectory() as work:
        normalized = Path(work) / "partial.csv"
        with normalized.open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(expected + ["volume"])
            writer.writerows(row + ["0"] for row in records[start:])
        frame = tv.read_export(normalized, interval).iloc[:-1]
    required = ["BTA_abs", "BTA_hl2", "BTA_hlc3", "BTA_ohlc4"]
    if frame[required].isna().any().any():
        raise ValueError("Incomplete market prefix")
    reference = frame.filter(regex="^BTA_").drop(columns="BTA_vwma").rename(columns=lambda k: k[4:])
    result = replay(case, frame[tv.BARS], reference, partial=True)
    result["second_moment"] = deviation_diagnostic(
        frame.close, reference.stdev, 5 if case == "market5" else 14
    )
    result["companions"] = {
        key: companion_windows(frame, bars, case) for key, bars in (companions or {}).items()
    }
    result.update(
        case=case,
        status="OPEN",
        interval=interval,
        sha256=tv.sha(path),
        excluded_tail=1,
        skipped=["vwma"],
        unverified=["marker", "precision", "closed flag", "volume"],
    )
    return result
