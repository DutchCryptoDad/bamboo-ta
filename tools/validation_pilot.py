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
    PROJECT,
    PROFILES,
    discrete,
    compare,
    dashboard,
    dossier,
    save_json,
    sha,
)

CASES = {
    "simple_moving_average": ({"length": 10}, {"sma": "sma"}),
    "exponential_moving_average": ({"length": 20}, {"ema": "ema"}),
    "relative_strength_index": ({}, {"RSI_14": "rsi"}),
    "average_true_range": ({}, {"atr": "atr"}),
    "bollinger_bands": ({}, {"bb_middle": "bb", "bb_upper": "bb_upper", "bb_lower": "bb_lower"}),
    "macd": (
        {},
        {"MACD_12_26_9": "macd", "MACDs_12_26_9": "macd_signal", "MACDh_12_26_9": "macd_hist"},
    ),
    "supertrend": (
        {"length": 10},
        {"supertrend_10_3.0": "supertrend", "supertrend_direction_10_3.0": "direction"},
    ),
    "ichimoku_cloud": (
        {},
        {"ITS_9": "tenkan", "IKS_26": "kijun", "ISA_9": "span_a", "ISB_26": "span_b"},
    ),
    "double_macd_x": (
        {},
        {"macd_1": "macd", "macd_2": "second", "fractal_top": "top", "fractal_bot": "bottom"},
    ),
    "nadaraya_watson_smoothers": ({"lookback": 40}, {"nwe": "kernel"}),
}


def fixture(kind="wave", n=160):
    t = np.arange(n, dtype=float)
    c = {
        "wave": 100 + 6 * np.sin(t / 4) + np.cos(t / 9),
        "flat": 100 + t * 0,
        "up": 100 + t,
        "down": 300 - t / 2,
        "jump": 100 + (t >= n // 2) * 70,
        "ties": 100 + np.floor(t % 8 / 2),
        "zero_volume": 100 + t / 10,
        "extreme": 1e6 + 1e3 * np.sin(t),
        "missing": 100 + t,
        "short": 100 + t,
        "gap": 100 + t,
        "duplicate": 100 + t,
    }[kind]
    idx = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    bars = pd.DataFrame(
        dict(
            open=c,
            high=c + 1,
            low=c - 1,
            close=c,
            volume=0 if kind == "zero_volume" else 10 + t % 7,
        ),
        index=idx,
    )
    if kind == "missing":
        bars.iloc[n // 2, 3] = np.nan
    if kind == "gap":
        bars = bars.drop(idx[n // 2])
    if kind == "duplicate":
        bars.index = idx.repeat(2)[:n]
    return bars.iloc[:3] if kind == "short" else bars


def supertrend_outputs(length):
    return {
        f"supertrend{suffix}_{length}_3.0": label
        for suffix, label in [
            ("", "supertrend"),
            ("_direction", "direction"),
            ("_long", "trend_long"),
            ("_short", "trend_short"),
            ("_upper_band", "trend_upper"),
            ("_lower_band", "trend_lower"),
        ]
    }


# The historical PineTS archive and TradingView script retain their original mappings.
ANALYTICAL = dict(CASES)
ANALYTICAL["supertrend"] = ({"length": 10}, supertrend_outputs(10))


NWE_OUTPUTS = dict(
    nwe="kernel",
    nwe_trend="kernel_direction",
    nwe_reversal="reversal",
    nwe_bullish="bullish",
    nwe_bearish="bearish",
)
ANALYTICAL["nadaraya_watson_smoothers"] = ({"lookback": 40}, NWE_OUTPUTS)


def kernel_reference(bars, lookback):
    """Normalize each available Gaussian window, then compare adjacent estimates."""
    weights = [math.exp(-j * j / 128) for j in range(lookback)]
    prices = bars.close.tolist()
    rows = []
    previous, side = math.nan, 0
    for i in range(len(prices)):
        available = weights[: i + 1]
        estimate = math.fsum(w * prices[i - j] for j, w in enumerate(available)) / math.fsum(
            available
        )
        new_side = (
            math.nan
            if not i
            else (
                0
                if math.isclose(estimate, previous, rel_tol=8 * sys.float_info.epsilon)
                else 1
                if estimate > previous
                else -1
            )
        )
        reversal = new_side if side * new_side == -1 else 0
        rows.append(
            (
                estimate,
                new_side,
                reversal,
                estimate if new_side == 1 else math.nan,
                estimate if new_side == -1 else math.nan,
            )
        )
        previous, side = estimate, new_side
    return pd.DataFrame(rows, index=bars.index, columns=list(NWE_OUTPUTS.values()))


def oracle(bars, *, trend_length=10):
    """Fixed scalar definitions for the wave fixture, independent of pandas rolling/ewm."""
    c = bars.close.tolist()
    h, low = bars.high.tolist(), bars.low.tolist()
    tr, second, rows = [], [], []
    ema = {}
    nan = math.nan
    direction = 1
    prev_upper, prev_lower = math.inf, -math.inf

    def smooth(k, value, alpha):
        ema[k] = (1 - alpha) * ema.get(k, value) + alpha * value
        return ema[k]

    for i, v in enumerate(c):

        def midpoint(n, j=i):
            if j < n - 1:
                return nan
            return (max(h[j - n + 1 : j + 1]) + min(low[j - n + 1 : j + 1])) / 2

        window = c[max(0, i - 19) : i + 1]
        mid = statistics.mean(window) if len(window) == 20 else nan
        width = 2 * statistics.pstdev(window) if len(window) == 20 else nan
        prev = c[max(0, i - 1)]
        tr.append(max(prev, h[i]) - min(prev, low[i]))
        band = 3 * smooth("range", tr[-1], 1 / trend_length)
        upper, lower = (h[i] + low[i]) / 2 + band, (h[i] + low[i]) / 2 - band
        if v > prev_upper or v < prev_lower:
            direction = 1 if v > prev_upper else -1
        elif i and direction == 1:
            lower = max(prev_lower, lower)
        elif i:
            upper = min(prev_upper, upper)
        prev_upper, prev_lower = upper, lower
        delta = [(c[j] - c[j - 1]) * (13 / 14) ** (i - j) for j in range(1, i + 1)]
        movement = math.fsum(map(abs, delta))
        macd = smooth(12, v, 2 / 13) - smooth(26, v, 2 / 27)
        signal = smooth("signal", macd, 0.2)
        second.append(smooth(5, v, 2 / 6) - smooth(15, v, 2 / 16))
        center = second[-3] if i >= 4 else nan
        neighbors = second[-5:-3] + second[-2:]
        rows.append(
            dict(
                sma=statistics.mean(c[i - 9 : i + 1]) if i >= 9 else nan,
                ema=smooth(20, v, 2 / 21),
                rsi=100 * math.fsum(max(0, d) for d in delta) / movement
                if i >= 14 and movement
                else nan,
                atr=statistics.mean(tr[-14:]),
                bb=mid,
                bb_upper=mid + width,
                bb_lower=mid - width,
                macd=macd,
                macd_signal=signal,
                macd_hist=macd - signal,
                supertrend=(lower if direction == 1 else upper) if i else nan,
                direction=direction if i >= trend_length else nan,
                trend_long=lower if i and direction > 0 else nan,
                trend_short=upper if i and direction < 0 else nan,
                trend_upper=upper,
                trend_lower=lower,
                tenkan=midpoint(9),
                kijun=midpoint(26),
                span_a=(midpoint(9, i - 25) + midpoint(26, i - 25)) / 2,
                span_b=midpoint(52, i - 25),
                second=second[-1],
                top=center if center > max(neighbors) else nan,
                bottom=center if center < min(neighbors) else nan,
            )
        )
    return pd.concat([pd.DataFrame(rows, index=bars.index), kernel_reference(bars, 40)], axis=1)


MACD_SWITCHES = dict(
    show_counter_trend=True, show_hidden_bullish_div=True, show_hidden_bearish_div=True
)
MACD_OUTPUTS = dict(CASES["double_macd_x"][1])
MACD_OUTPUTS.update(
    {
        key: key
        for key in (
            "atlas_zone",
            "chop",
            "chop_zone",
            "regular_bearish_div",
            "hidden_bearish_div",
            "regular_bullish_div",
            "hidden_bullish_div",
            "long_trend_signal",
            "long_counter_signal",
            "short_trend_signal",
            "short_counter_signal",
            "buy_signal",
            "sell_signal",
            "ploff",
        )
    }
)
ANALYTICAL["double_macd_x"] = (MACD_SWITCHES, MACD_OUTPUTS)


def signal_wave():
    """Two additional frequencies and asymmetric wicks exercise both divergence types."""
    bars = fixture()
    t = np.arange(len(bars))
    bars["close"] += 1.3 * np.sin(t * 1.7) + 1.4 * np.sin(t / 11)
    bars["open"] = bars.close
    bars["high"] = bars.close + 1 + np.cos(t / 7) ** 2
    bars["low"] = bars.close - 1 - np.sin(t / 9) ** 2
    return bars


def double_reference(bars, *, enabled):
    """Fixed 12/26 and 5/15 EMA pairs, with or without the three optional signals."""
    base = oracle(bars)
    slow, fast = base.macd.tolist(), base.second.tolist()
    high, low, close = bars.high.tolist(), bars.low.tolist(), bars.close.tolist()
    prior = {}
    atlas_average = 0.0
    rows = []
    for i, (a, b) in enumerate(zip(slow, fast)):
        width = 0.0
        if i >= 19:
            window = close[i - 19 : i + 1]
            sigma = statistics.pstdev(window)
            upper = statistics.fmean(window) + 2 * sigma
            if upper > 0:
                width = 40 * math.sqrt(sigma / upper)
        atlas_average += (width - atlas_average) * 2 / 121
        chop = math.nan
        if i >= 14:
            spans = [
                (min(low[j], close[j - 1]), max(high[j], close[j - 1]))
                for j in range(i - 13, i + 1)
            ]
            height = max(y for _, y in spans) - min(x for x, _ in spans)
            if height > 0:
                chop = 100 * math.log(math.fsum(y - x for x, y in spans) / height, 14)
        flags = {}
        for side, prices, peak in (
            ("bearish", high, base.top.iat[i]),
            ("bullish", low, base.bottom.iat[i]),
        ):
            regular = hidden = False
            if math.isfinite(peak):
                # The oscillator extremum belongs to candle i-2 and becomes known on i.
                price = prices[i - 2]
                if side in prior:
                    old_price, old_peak = prior[side]
                    if side == "bearish":
                        regular = price > old_price and peak < old_peak
                        hidden = price < old_price and peak > old_peak
                    else:
                        regular = price < old_price and peak > old_peak
                        hidden = price > old_price and peak < old_peak
                prior[side] = price, peak
            flags[f"regular_{side}_div"] = regular
            flags[f"hidden_{side}_div"] = enabled and hidden
        last_a, last_b = (slow[i - 1], fast[i - 1]) if i else (math.nan, math.nan)
        long = last_b <= 0 < b and last_a < a < 0
        short = last_b >= 0 > b and last_a > a > 0
        counter_long = enabled and last_b <= last_a and a < b < 0
        counter_short = enabled and last_b >= last_a and a > b > 0
        rows.append(
            dict(
                atlas_zone=int(width <= 0.8 * atlas_average),
                chop=chop,
                chop_zone=int(chop >= 50),
                **flags,
                long_trend_signal=long,
                short_trend_signal=short,
                long_counter_signal=counter_long,
                short_counter_signal=counter_short,
                buy_signal=long or counter_long,
                sell_signal=short or counter_short,
                ploff=3 * max(fast[i - 99 : i + 1]) / 16 if i >= 99 else 0.0,
            )
        )
    return pd.concat([base, pd.DataFrame(rows, index=bars.index)], axis=1)


def archive(folder, out):
    """Re-score stored pairs separately from current code, then replay PineTS wave inputs."""
    checks = {
        name: checksum
        for checksum, name in (
            s.split(maxsplit=1) for s in (folder / "SHA256SUMS").read_text().splitlines()
        )
    }
    for name in ("waarden.json.gz", "omgeving.json", "indicators.pine", "wave.csv"):
        if sha(folder / name) != checks[name]:
            raise ValueError(f"Reference checksum failed: {name}")
    with gzip.open(folder / "waarden.json.gz") as stream:
        values = json.load(stream)
    counts = Counter()
    inventory = {}
    for key, pair in values.items():
        expected, actual = (pd.Series(a, dtype=float) for a in pair)
        metric = compare(
            expected,
            actual,
            decimals=16,
            profile="external",
            exact=discrete(key.split("/")[-1], expected),
        )
        counts[key.split("/")[0] + "/" + metric["status"]] += 1
        inventory[key] = metric
    save_json(
        out / "archive.json",
        dict(
            stored_pairs=inventory,
            counts=dict(counts),
            original_atol=json.loads((folder / "omgeving.json").read_text())["atol"],
            profile="external",
            **PROFILES["external"]._asdict(),
        ),
    )
    print("Historical pairs", counts)
    bars = pd.read_csv(folder / "wave.csv")
    bars.index = pd.to_datetime(bars.openTime, unit="ms", utc=True)
    for name, (params, outputs) in list(CASES.items())[:7]:
        labels = {k: ("supertrend_dir" if v == "direction" else v) for k, v in outputs.items()}
        ref = pd.DataFrame(
            {v: values["PineTS/wave/Bamboo/" + v][0] for v in labels.values()},
            index=bars.index,
            dtype=float,
        )
        spec = dict(name=name, params=params, outputs=labels, decimals=16)
        source = dict(
            provider="PineTS wave · archived floats",
            data=checks["wave.csv"],
            script=checks["indicators.pine"],
            reference=checks["waarden.json.gz"],
        )
        report = dossier(
            out / "pinets" / name, bars, spec, source, reference=ref, profile="external"
        )
        print(name, {k: v["differences"] for k, v in report["outputs"].items()})


def pilot(out, exhaustive=False):
    bars = fixture()
    expected = oracle(bars)
    failed = []
    source = dict(provider="Analytical wave · Bamboo conventions", oracle=sha(Path(__file__)))
    active = signal_wave()

    def check(group, name, params, outputs, data, reference, start, disabled=()):
        spec = dict(name=name, params=params, outputs=outputs, decimals=16)
        cuts = (
            range(start, len(data))
            if exhaustive
            else sorted(
                {start, len(data) - 1, *(i for i in (52, 120, 520) if start < i < len(data))}
            )
        )
        report = dossier(
            out / group / name, data, spec, source, cuts, reference, profile="mathematical"
        )
        if report["timing"]["status"] != "PASS" or report["unmapped"]:
            failed.append((group, name, "timing or coverage"))
        if not disabled and report["validation"]["level"] != "V2":
            failed.append((group, name, "V2 required"))
        for key, result in report["outputs"].items():
            if key in disabled:
                if (
                    result["status"] != "NO_TRANSITION"
                    or result["actual_nonzero"]
                    or result["compared"] != len(data)
                ):
                    failed.append((group, name, key, "expected disabled signal"))
            elif result["status"] != "MATCH":
                failed.append((group, name, key, result["differences"], result["maximum"]))

    for name, (params, outputs) in ANALYTICAL.items():
        if name == "double_macd_x":
            check(
                "analytical",
                name,
                params,
                outputs,
                active,
                double_reference(active, enabled=True),
                100,
            )
            check(
                "defaults",
                name,
                {},
                outputs,
                active,
                double_reference(active, enabled=False),
                100,
                disabled={
                    "hidden_bearish_div",
                    "hidden_bullish_div",
                    "short_counter_signal",
                    "long_counter_signal",
                },
            )
        else:
            start = {"supertrend": 11, "nadaraya_watson_smoothers": 40}.get(name, 52)
            check("analytical", name, params, outputs, bars, expected, start)
    check(
        "defaults", "supertrend", {}, supertrend_outputs(7), bars, oracle(bars, trend_length=7), 8
    )
    long_wave = fixture(n=540)
    check(
        "defaults",
        "nadaraya_watson_smoothers",
        {},
        NWE_OUTPUTS,
        long_wave,
        kernel_reference(long_wave, 500),
        500,
    )
    print("Analytical pilot", len(CASES), "exceptions", failed)
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PROJECT / "local")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--exhaustive", action="store_true")
    args = parser.parse_args()
    errors = pilot(args.output, args.exhaustive)
    if args.archive:
        archive(args.archive, args.output)
    dashboard(args.output)
    sys.exit(bool(errors))
