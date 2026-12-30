"""Reviewed extraction map for the pinned Expansion 002 archive revisions."""

import hashlib
import json
import re

from tools import validate_pine as pine
from tools import validate_tradingview as tv

PROJECT = tv.ROOT / "projects/automated-tradingview-v4-validation"
SOURCES = tv.ROOT / "projects/pine-script-indicator-expansion-002/sources.json"
CASES = json.loads(SOURCES.read_text(encoding="utf-8"))

# Zero-based inclusive line ranges, local constants in source order, exported
# expressions. ! marks boolean events. The archive digest pins the entire file.
MAP = {
    "swing_failure_pattern": ("10-13", "lookback ignore", "!bull !bear"),
    "turtle_soup_extremes": ("7-24", "period", "!upper !lower"),
    "filtered_false_breakout": ("22-38", "swingLookback useVolFilter", "!bullSignal !bearSignal"),
    "swing_percentile_lines": ("9-24", "swing_lookback", "lastSwingHigh lastSwingLow p25 p50 p75"),
    "rolling_pivot_support_resistance": (
        "9-24",
        "lookback_piv",
        "first_support first_resistance !found_support !found_resistance",
    ),
    "monster_breakout_index": ("6-11", "per", "ind"),
    "varadi_oscillator": ("8-9", "prank len", "dvo"),
    "average_sentiment_oscillator": ("7-21", "length mode", "ASOBulls ASOBears"),
    "larry_williams_proxy_index": ("12-16", "length", "lwpi"),
    "composite_index": (
        "13-19 34-35",
        "rsiper momper smapershort",
        "ci sma_ci_short sma_ci_long !ci_cross_up !ci_cross_down",
    ),
    "dahl_oscillator": ("9", "len", "DahlOscillator"),
    "extreme_duration": ("10-13", "length upper_barrier lower_barrier", "!buy !sell"),
    "price_change_sentiment_index": ("36-48", "smoothingPeriod", "smoothedNormalized"),
    "per_volume_price_impact": ("11-13", "log", "plt"),
    "volume_range_imbalance": (
        "19-46",
        "len vol_mult range_mult",
        "!is_bullish_imbalance !is_bearish_imbalance !hiddenMarker",
    ),
    "volume_spread_signals": (
        "10 15-26",
        "len sensibility sensibility_2",
        "vol_up vol_down vol_up_avg vol_down_avg",
    ),
    "up_down_volume_ratio": ("21-25", "maLength", "upDnVolRatio"),
    "wick_pressure_score": ("11-18", "per", "Escore emaEscore"),
    "dirty_market_index": ("8-14", "n", "ta.sma(dirty_index,n)"),
    "katsanos_congestion_index": ("15", "D1 Period", "ta.ema(CI,Period)"),
    "historical_volatility_differential": ("13-17", "fast slow signal_length", "hvdif"),
    "volatility_trigger_index": ("20-21", "length", "vol"),
    "gap_size": ("14-20", "percent trig_value", "gap_value !triggered !upEvent !downEvent"),
    "alpha_sutte": ("5-26 30-32 36-37 45", "len", "a_t0 SutteLMA SutteHMA Combo"),
    "time_series_lag_reduction_filter": (
        "12-13",
        "seriesLength lagReduce",
        "lagFilter exampleSeries",
    ),
}


def extract(name, source, params):
    """Keep local Pine state separate for every configuration and every call."""
    ranges, inputs, outputs = MAP[name]
    lines = source.splitlines()
    body = []
    for span in ranges.split():
        limits = list(map(int, span.split("-")))
        for line in lines[limits[0] : limits[-1] + 1]:
            line = line.split("//")[0].rstrip()
            if line.strip():
                body.append(line)
    code = "\n".join(body)
    if name == "swing_failure_pattern":
        for var, pos in (("bull", 16), ("bear", 15)):
            code += f"\n{var} = " + lines[pos].split("plotchar(")[1].split("?")[0].strip()
    elif name == "turtle_soup_extremes":
        for var, pos in (("upper", 26), ("lower", 27)):
            code += f"\n{var} = " + lines[pos].split("plotshape(")[1].split(",")[0]
        if params["quiet"] == 2:
            code = re.sub(r" or (high|low)\[3\].*?\)", ")", code)
    elif name == "rolling_pivot_support_resistance":
        code = code.replace("pivot_point, 12", f"pivot_point, {params['envelope']}")
    elif name == "composite_index":
        code = code.replace("ci, 13", f"ci, {params['fast']}").replace(
            "ci, 33", f"ci, {params['slow']}"
        )
    elif name == "dahl_oscillator":
        # Evaluate the repeated SMA spread once per candle before extrema.
        spread = "sma(close,len)-sma(close[15],len)"
        if code.count(spread) != 4:
            raise ValueError("Unexpected Dahl expression")
        length = params["smooth"]
        code = (
            f"spread = {spread.replace('[15]', '[' + str(params['lag']) + ']')}\n"
            f"bottom = ta.lowest(spread,{length})\n"
            f"width = ta.highest(spread,{length}) - bottom\n"
            "scaled = width == 0 ? na : (spread - bottom) / width\n"
            f"DahlOscillator = ta.ema(scaled,{length}) * 100"
        )
    elif name == "extreme_duration" and params["duration"] == 3:
        code = re.sub(r" and rsi\[5\].*", "", code)
    elif name == "volume_range_imbalance":
        # The public event is the plotted dot, which excludes anomalies.
        code += "\nhiddenMarker = hidden_activity and not is_anomaly"
    elif name == "wick_pressure_score":
        code = code.replace("Escore,50", f"Escore,{params['smooth']}")
    elif name == "time_series_lag_reduction_filter":
        code = code.replace("seriesSource", "close")
    elif name == "gap_size":
        code = code.replace('mode == "%"', "percent")
        for var, pos in (("upEvent", 33), ("downEvent", 34)):
            code += f"\n{var} = " + lines[pos].split("alertcondition(")[1].split(",")[0]

    code = re.sub(
        r"(?<![.\w])(ema|sma|lowest|highest|percentrank|roc|stdev|wma)\(", r"ta.\1(", code
    )
    code = re.sub(r"(?<![.\w])(sqrt|log|exp|avg)\(", r"math.\1(", code)
    args = [f"{key} = {json.dumps(value)}" for key, value in zip(inputs.split(), params.values())]
    values = [f"({out[1:]} ? 1 : 0)" if out.startswith("!") else out for out in outputs.split()]
    return "\n".join(args + [code, "[" + ", ".join(values) + "]" if len(values) > 1 else values[0]])


def studies(archive):
    # The reviewed order binds positional Pine constants and tuple outputs.
    if tv.sha(SOURCES) != "d6cc4e5205e018ead4e0b430944615a5b5b1e6108d89d05c612f4c89ee486455":
        raise ValueError("Re-review changed source mapping before extracting studies")
    if set(MAP) != set(CASES):
        raise ValueError("Incomplete extraction map")
    for category in sorted({v["category"] for v in CASES.values()}):
        text = ["//@version=6", f'indicator("BTA 002 {category}", precision=12, max_bars_back=500)']
        specs, plots = [], {}
        for name, case in CASES.items():
            if case["category"] != category:
                continue
            source = pine.archived(archive, case)
            if (
                case["license"] != "MPL-2.0"
                or "mozilla.org/MPL/2.0" not in source
                or f"//@version={case['pine']}" not in source
            ):
                raise ValueError(f"Unreviewed source: {name}")
            text.extend(
                [
                    "",
                    f"// {name} | {case['author']} | {case['url']}",
                    f"// Modified for verification. Pine {case['pine']} | {case['sha256']}",
                ]
            )
            text.extend(
                line
                for line in source.splitlines()
                if line.startswith("//")
                and any(k in line for k in ("mozilla.org", "©", "original idea"))
            )
            for variant, suffix in (("defaults", ""), ("alternate", "_alt")):
                key = name + suffix
                params = {k: case[variant][k] for k in case["defaults"]}
                body = extract(name, source, params)
                outputs = {k: k + suffix for k in case["outputs"]}
                if len(outputs) != len(MAP[name][2].split()):
                    raise ValueError(f"Missing expression: {name}")
                ident = f"b{case['script_id']}{suffix}"
                text += [f"{ident}() =>", "    " + body.replace("\n", "\n    ")]
                variables = [f"{ident}_{i}" for i in range(len(outputs))]
                lhs = variables[0] if len(variables) == 1 else "[" + ", ".join(variables) + "]"
                text.append(f"{lhs} = {ident}()")
                plots.update(zip(outputs.values(), variables))
                specs.append(
                    dict(
                        id=key,
                        name=name,
                        params=params if suffix else {},
                        outputs=outputs,
                        signals=case["signals"],
                        decimals=12,
                        new_indicator=True,
                    )
                )
        plots.update(bta_volume="volume", bta_bar="bar_index", bta_precision="1.234567891234")
        token = hashlib.sha256(json.dumps([text, plots, specs]).encode()).hexdigest()[:12]
        prefix = f"bta_{token}_"
        for label, variable in plots.items():
            text.append(f'plot({variable}, title="{prefix}{label}")')
        script = "\n".join(text) + "\n"
        yield (
            category,
            script,
            dict(
                batch=category,
                profile="external",
                cases=specs,
                context=dict(
                    prefix=prefix,
                    script_file=category + ".pine",
                    script_sha256=hashlib.sha256(script.encode()).hexdigest(),
                ),
            ),
        )
