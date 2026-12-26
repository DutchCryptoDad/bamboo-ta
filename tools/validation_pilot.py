"""Independent, fixed validation cases. These are test oracles, not library APIs."""
from __future__ import annotations

import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.validate_tradingview import (
    BARS, PROJECT, TOL, calculate, compare, dashboard, dossier, save_json, sha,
)

CASES = {
    "simple_moving_average": ({"length": 10}, {"sma": "sma"}),
    "exponential_moving_average": ({"length": 20}, {"ema": "ema"}),
    "relative_strength_index": ({}, {"RSI_14": "rsi"}),
    "average_true_range": ({}, {"atr": "atr"}),
    "bollinger_bands": ({}, {"bb_middle": "bb", "bb_upper": "bb_upper", "bb_lower": "bb_lower"}),
    "macd": ({}, {"MACD_12_26_9": "macd", "MACDs_12_26_9": "macd_signal", "MACDh_12_26_9": "macd_hist"}),
    "supertrend": ({"length": 10}, {"supertrend_10_3.0": "supertrend", "supertrend_direction_10_3.0": "direction"}),
    "ichimoku_cloud": ({}, {"ITS_9": "tenkan", "IKS_26": "kijun", "ISA_9": "span_a", "ISB_26": "span_b"}),
    "double_macd_x": ({}, {"macd_1": "macd", "macd_2": "second", "fractal_top": "top", "fractal_bot": "bottom"}),
    "nadaraya_watson_smoothers": ({"lookback": 40}, {"nwe": "kernel"}),
}


def fixture(kind="wave", n=160):
    t = np.arange(n, dtype=float)
    c = {"wave": 100 + 6*np.sin(t/4) + np.cos(t/9),
         "flat": 100 + t*0, "up": 100+t, "down": 300-t/2,
         "jump": 100 + (t >= n//2)*70, "ties": 100 + np.floor(t % 8 / 2),
         "zero_volume": 100 + t/10, "extreme": 1e6 + 1e3*np.sin(t),
         "missing": 100+t, "short": 100+t, "gap": 100+t, "duplicate": 100+t}[kind]
    idx = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    bars = pd.DataFrame(dict(open=c, high=c+1, low=c-1, close=c,
                             volume=0 if kind == "zero_volume" else 10+t % 7), index=idx)
    if kind == "missing":
        bars.iloc[n//2, 3] = np.nan
    if kind == "gap":
        bars = bars.drop(idx[n//2])
    if kind == "duplicate":
        bars.index = idx.repeat(2)[:n]
    return bars.iloc[:3] if kind == "short" else bars


def oracle(bars):
    """Fixed scalar definitions for the wave fixture, independent of pandas rolling/ewm."""
    c = bars.close.tolist()
    h, low = bars.high.tolist(), bars.low.tolist()
    tr, second, rows = [], [], []
    ema = {}
    nan = math.nan
    direction = 1
    prev_upper, prev_lower = math.inf, -math.inf

    def smooth(k, value, alpha):
        ema[k] = (1-alpha)*ema.get(k, value) + alpha*value
        return ema[k]

    for i, v in enumerate(c):
        def midpoint(n, j=i):
            if j < n-1:
                return nan
            return (max(h[j-n+1:j+1]) + min(low[j-n+1:j+1]))/2

        window = c[max(0, i-19):i+1]
        mid = statistics.mean(window) if len(window) == 20 else nan
        width = 2*statistics.pstdev(window) if len(window) == 20 else nan
        prev = c[max(0, i-1)]
        tr.append(max(prev, h[i])-min(prev, low[i]))
        band = 3*smooth("range", tr[-1], 0.1)
        upper, lower = (h[i]+low[i])/2+band, (h[i]+low[i])/2-band
        if v > prev_upper or v < prev_lower:
            direction = 1 if v > prev_upper else -1
        elif i and direction == 1:
            lower = max(prev_lower, lower)
        elif i:
            upper = min(prev_upper, upper)
        prev_upper, prev_lower = upper, lower
        delta = [(c[j]-c[j-1])*(13/14)**(i-j) for j in range(1, i+1)]
        movement = math.fsum(map(abs, delta))
        macd = smooth(12, v, 2/13)-smooth(26, v, 2/27)
        signal = smooth("signal", macd, 0.2)
        second.append(smooth(5, v, 2/6)-smooth(15, v, 2/16))
        center = second[-3] if i >= 4 else nan
        neighbors = second[-5:-3]+second[-2:]
        weights = [math.exp(-j*j/128) for j in range(min(i+1, 40))]
        rows.append(dict(
            sma=statistics.mean(c[i-9:i+1]) if i >= 9 else nan,
            ema=smooth(20, v, 2/21),
            rsi=100*math.fsum(max(0, d) for d in delta)/movement if i >= 14 and movement else nan,
            atr=statistics.mean(tr[-14:]), bb=mid, bb_upper=mid+width, bb_lower=mid-width,
            macd=macd, macd_signal=signal, macd_hist=macd-signal,
            supertrend=(lower if direction == 1 else upper) if i else nan,
            direction=direction if i >= 10 else nan,
            tenkan=midpoint(9), kijun=midpoint(26),
            span_a=(midpoint(9, i-25)+midpoint(26, i-25))/2, span_b=midpoint(52, i-25),
            second=second[-1], top=center if center > max(neighbors) else nan,
            bottom=center if center < min(neighbors) else nan,
            kernel=math.fsum(w*c[i-j] for j, w in enumerate(weights))/math.fsum(weights)))
    return pd.DataFrame(rows, index=bars.index)


def archive(folder, out):
    """Re-score stored pairs separately from current code, then replay PineTS wave inputs."""
    checks = {name: checksum for checksum, name in
              (s.split(maxsplit=1) for s in (folder / "SHA256SUMS").read_text().splitlines())}
    for name in ("waarden.json.gz", "omgeving.json", "indicators.pine", "wave.csv"):
        if sha(folder / name) != checks[name]:
            raise ValueError(f"Reference checksum failed: {name}")
    with gzip.open(folder / "waarden.json.gz") as stream:
        values = json.load(stream)
    counts = Counter()
    inventory = {}
    for key, pair in values.items():
        metric = compare(*(pd.Series(a, dtype=float) for a in pair), decimals=16)
        counts[key.split("/")[0]+"/"+metric["status"]] += 1
        inventory[key] = metric
    save_json(out / "archive.json", dict(stored_pairs=inventory, counts=dict(counts),
                                        original_atol=json.loads((folder/"omgeving.json").read_text())["atol"],
                                        atol=TOL, rtol=0))
    print("Historical pairs", counts)
    bars = pd.read_csv(folder/"wave.csv")
    bars.index = pd.to_datetime(bars.openTime, unit="ms", utc=True)
    for name, (params, outputs) in list(CASES.items())[:7]:
        labels = {k: ("supertrend_dir" if v == "direction" else v) for k, v in outputs.items()}
        ref = pd.DataFrame({v: values["PineTS/wave/Bamboo/"+v][0] for v in labels.values()},
                           index=bars.index, dtype=float)
        spec = dict(name=name, params=params, outputs=labels, decimals=16)
        source = dict(provider="PineTS wave · archived floats", data=checks["wave.csv"],
                      script=checks["indicators.pine"], reference=checks["waarden.json.gz"])
        report = dossier(out/"pinets"/name, bars, spec, source, reference=ref)
        print(name, {k: v["differences"] for k, v in report["outputs"].items()})


def pilot(out, exhaustive=False):
    bars = fixture()
    expected = oracle(bars)
    failed = []
    for name, (params, outputs) in CASES.items():
        spec = dict(name=name, params=params, outputs=outputs, decimals=16)
        source = dict(provider="Analytical wave · Bamboo conventions", oracle=sha(Path(__file__)))
        start = 100 if name == "double_macd_x" else 52
        cuts = range(start, len(bars)) if exhaustive else [start, 120, 159]
        report = dossier(out/"analytical"/name, bars, spec, source, cuts, expected)
        if report["timing"]["status"] != "PASS":
            failed.append((name, "timing"))
        for key, result in report["outputs"].items():
            if result["status"] != "MATCH":
                failed.append((name, key, result["differences"], result["maximum"]))
    print("Analytical pilot", len(CASES), "exceptions", failed)
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PROJECT/"local")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--exhaustive", action="store_true")
    args = parser.parse_args()
    errors = pilot(args.output, args.exhaustive)
    if args.archive:
        archive(args.archive, args.output)
    dashboard(args.output)
    sys.exit(bool(errors))
