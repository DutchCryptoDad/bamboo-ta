"""Check both reviewed configurations against independent formulas and PineTS."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import (
    validate_pine as pine,
    validate_tradingview as tv,
    validation_levels as levels,
    expansion_004_reference as oracle,
)

sources = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-004/sources.json").read_text()
)
cases = {
    name: dict(case, id=sources[name]["script_id"], sha256=sources[name]["sha256"])
    for name, case in oracle.CASES.items()
}


# Expressions for the independent PineTS study. Variable names are scoped per configuration.
def study(i, d):
    p = d.get
    n = p("length")
    if i == 251:
        return f"ta.sma(close > open ? volume : 0, {n});ta.sma(close < open ? volume : 0, {n})"
    if i == 1145:
        return f"close/ta.sma(ohlc4,{n});ta.highest(A,{p('lookback')});ta.lowest(A,{p('lookback')});(B+C)/2;ta.linreg(A,{n},0)"
    if i == 1420:
        return f"!close-ta.sma(close,{n});!ta.lowest(A,{n});!ta.highest(A,{n})-B;C==0 ? na : 100*(A-B)/C;ta.sma(D,{n})"
    if i == 1477:
        return f"ta.sma(volume,{n})*{p('threshold')}/100;ta.sma(A,{n});volume>A"
    if i == 3377:
        a, b = p("length1"), p("length2")
        return f"close[{a}];close[{b}];ta.sma(close,{a});ta.sma(close,{b});close-A+close-B;math.max(A,B,C,D);math.min(A,B,C,D)"
    if i == 3470:
        return (
            f"ta.lowest(low,{p('period')});ta.highest(high,{p('period')});"
            + "".join(f"A+(B-A)*{j}/6;" for j in range(1, 6))
            + f"!ta.sma(close,{p('fast')});!ta.sma(close,{p('slow')});H>I;H<I"
        )
    if i == 4838:
        return f"volume*ohlc4;ta.sma(A,{n})"
    if i == 5123:
        return f"(ta.highest(high,{n})+ta.lowest(low,{n}))/2;!ta.stdev(close,{n});!ta.highest(B,{n})*{p('multiplier')};A+C;A-C"
    if i == 5211:
        return f"!math.max(high,close[1])-math.min(low,close[1]);math.max(ta.sma(A*100/close[1],{n})/2,{2 * p('taker_fees')})*close[1]/100"
    if i == 31958:
        k = p("period_k")
        return f"!ta.lowest(low,{k});!ta.highest(high,{k});ta.sma(100*(close-A)/(B-A),{p('smooth_k')});ta.sma(C,{p('smooth_d')});ta.crossover(C,D) and C<20 and D<20;ta.crossunder(C,D) and C>80 and D>80"
    if i == 58899:
        return f"close>=open ? high-close+open-low : high-open+close-low;ta.sma(A,{n})*{p('multiplier')}"
    if i == 81152:
        return f"ta.roc(close,{p('inner_length')});ta.change(A,{p('outer_length')})"
    if i == 82335:
        b, k = p("band_length"), p("keltner_length")
        return f"!ta.sma(close,{b});!ta.stdev(close,{b})*2;!ta.ema(close,{k});!math.max(high,close[1])-math.min(low,close[1]);!ta.ema(D,{k})*2;(C+E-A-B)/close;(C-E-A+B)/close;(C-A)/close"
    if i == 82741:
        a, b = (
            ("high<low[1] ? low[1] : high", "low>high[1] ? high[1] : low")
            if p("close_gaps")
            else ("high", "low")
        )
        return (
            f"!{a};!{b};((close-B)/(A-B)-0.5)*"
            + ("volume" if p("apply_volume") else "1")
            + f";ta.sma(C,{n})"
        )
    if i == 86713:
        return f"100*ta.stdev(close,{n})/ta.sma(close,{n});A-ta.sma(A,{p('basis_length')})"
    if i == 92308:
        return f"ta.roc(close,{n});A>=6"
    if i == 96783:
        return f"ta.sma(close,{n});!2*ta.stdev(close,{n});A+B;A-B;ta.crossover(close,C) or ta.crossover(close,D);ta.crossunder(close,C) or ta.crossunder(close,D)"
    if i == 99178:
        return f"ta.roc(close,{n});ta.crossover(A,1.5);ta.crossunder(A,-1.5);B or C"
    if i == 110599:
        return f"ta.stdev(close,{n});ta.highest(A,10)"
    if i == 113764:
        return f"ta.sma(close*volume,{n})"
    if i == 115507:
        return (
            f"ta.sma(volume,{n});A+2*ta.stdev(volume,{n});volume<A;volume>A and volume<B;volume>B"
        )
    if i == 121287:
        return f"high==low ? 0 : volume*(close-low)/(high-low);high==low ? 0 : volume*(high-close)/(high-low);ta.sma(A,{n})*{n};ta.sma(B,{n})*{n}"
    if i == 121536:
        return f"ta.highest(high,{n});ta.lowest(low,{n});(A+B)/2"
    if i == 123345:
        rank = min(n - 1, max(0.0, n * p("percentile") / 100 - 0.5))
        lo = int(rank)
        q = f"(ta.percentile_nearest_rank(A,{n},{100 * (lo + 0.5) / n})*{1 - rank + lo}+ta.percentile_nearest_rank(A,{n},{100 * min(n - 0.5, lo + 1.5) / n})*{rank - lo})"
        return f"!(close/close[1]-1)*1000000;!{q}/1000000;!close/ta.sma(close,{n});!ta.stdev(A,{n})/ta.sma(A,{n});-(0.4*B+0.3*C/1.5+0.3*(1-D/0.5));ta.stdev(E,14);F>{p('chop_threshold')}"
    if i == 124740:
        return f"ta.sma(close,{p('short_window')});ta.sma(close,20);A-B;!ta.stdev(C,20)*{p('threshold')};C>D;C< -D"
    if i == 129482:
        return f"!ta.sma(close,{n});!2*ta.stdev(close,{n});math.abs(close-A)/B;math.abs(close-A-B)/B;math.abs(close-A+B)/B;ta.crossover(E,D);ta.crossunder(E,D)"
    if i == 129799:
        return f"!ta.sma(volume,50);!volume>=volume[1]*1.5 and volume>A;!ta.sma(close,{n});B and close>C;B and close<C"
    if i == 131327:
        return f"ta.sma(close,{n});!ta.stdev(close,{n});A+2*B;A-2*B;A+3*B;A-3*B;!(C-D)/A;G<ta.sma(G,100)*0.8;ta.crossover(close,C);ta.crossunder(close,D)"
    if i == 133168:
        return f"(high-low)/volume*100;volume/(ta.highest(high,{n})-ta.lowest(low,{n}))/1000;volume/(high-low)/10000;C/A"
    if i == 135798:
        return f"(high-low)*100/close;ta.sma(A,{n})"
    if i == 95954:
        return f"!ta.change(close,{n});!ta.highest(high,{n})-ta.lowest(low,{n});A*(1+A/B);A*(1-A/B);B/2;-B/2"
    raise KeyError(i)


def pack(names):
    code = '//@version=6\nindicator("Independent calculations")\n'
    labels = []
    specs = []
    for name in names:
        case = cases[name]
        for alt in (False, True):
            params = case["alternate"] if alt else {}
            key = name + ("_alt" if alt else "")
            prefix = "s" + str(case["id"]) + ("a" if alt else "") + "_"
            cols = iter(case["outputs"])
            mapping = {}
            for j, expr in enumerate(study(case["id"], {**case["defaults"], **params}).split(";")):
                var = prefix + chr(65 + j)
                part = re.sub(r"\b[A-Z]\b", lambda m: prefix + m[0], expr.lstrip("!"))
                part = re.sub(
                    r"ta\.(highest|lowest)\((\w+),(\d+)\)",
                    r"ta.\1(\2,math.min(bar_index+1,\3))",
                    part,
                )
                code += f"{var} = {part}\n"
                if expr.startswith("!"):
                    continue
                col = next(cols)
                label = prefix + col
                labels.append(label)
                mapping[col] = label
                code += (
                    f"plot({var}"
                    + (" ? 1 : 0" if col in case["signals"] else "")
                    + f', "{label}")\n'
                )
            assert not list(cols)
            specs.append(
                dict(
                    id=key,
                    name=name,
                    params=params,
                    outputs=mapping,
                    signals=case["signals"],
                    new_indicator=True,
                    decimals=12,
                )
            )
    return code, labels, specs


def validate(names, bars, runtime, root):
    passed = True
    code, labels, specs = pack(names)
    cache = {}

    def run(data):
        k = levels.bars_digest(data)
        if k not in cache:
            cache[k] = pine.execute(data, "pinets", runtime, labels, code)
        return cache[k]

    for spec in specs:
        name = spec["name"]
        key = spec["id"]
        case = cases[name]
        src = dict(
            archive_sha256=case["sha256"],
            runner=tv.sha(pine.PROJECT / "pinets.cjs"),
            version=pine.VERSIONS["pinets"],
            oracle=tv.sha(Path(oracle.__file__)),
        )
        form = lambda data: oracle.reference(data, name, name != key).rename(
            columns=spec["outputs"]
        )
        a = pine.run_case(
            root / key / "formula",
            bars,
            spec,
            dict(src, provider="Independent formula"),
            form,
            "mathematical",
        )
        b = pine.run_case(
            root / key / "engine",
            bars,
            spec,
            dict(src, provider="PineTS", sha256=hashlib.sha256(code.encode()).hexdigest()),
            run,
            "external",
        )
        verdict = levels.assess([a, b])
        print(key, verdict["level"], verdict["status"], flush=True)

        passed &= verdict["level"] == "V3" and verdict["status"] == "PASS"
    return passed


def check_archive(archive, datasets):
    """Check the discovery output on identical closed candles in both compiler modes."""
    from tools.discover_indicators import candidate, markets, replay, WINDOW

    data = markets(datasets)
    for name, source in sources.items():
        text = pine.archived(archive, source)
        plan = candidate(text)
        plain = candidate(text, optimize=False)
        if plan["omitted"]:
            raise ValueError(f"Incomplete source graph for {name}")
        label, column = source["plot"], source["output"]
        for market, bars in data.items():
            expected = replay(plan, plain, bars)[0][label].iloc[-WINDOW:]
            actual = tv.calculate(name, bars, {})[column].iloc[-WINDOW:]
            if not expected.index.equals(actual.index):
                raise ValueError(f"Index mismatch for {name} on {market}")
            metric = tv.compare(
                expected,
                actual,
                profile="external",
                decimals=12,
                new_indicator=True,
                exact=column in cases[name]["signals"],
            )
            if metric["status"] != "MATCH":
                raise ValueError(f"{name} {market} {column} {metric}")
    print(f"Archive focus comparisons passed for {len(sources)} indicators on {len(data)} markets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument(
        "--datasets", type=Path, help="Also replay discovery markets from this directory"
    )
    args = parser.parse_args()
    if args.datasets:
        check_archive(args.archive, args.datasets)
    for source in sources.values():
        pine.archived(args.archive, source)
    bars = oracle.market()
    with tempfile.TemporaryDirectory() as tmp:
        results = [
            validate(list(cases)[j : j + 4], bars, args.pinets.resolve(), Path(tmp))
            for j in range(0, len(cases), 4)
        ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
