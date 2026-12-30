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
    expansion_005_reference as oracle,
)

sources = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-005/sources.json").read_text()
)
cases = {
    name: dict(case, id=sources[name]["script_id"], sha256=sources[name]["sha256"])
    for name, case in oracle.CASES.items()
}


# Calculation studies use A-Z for preceding series and ! for intermediate lines.
STUDIES = {
    636: "hlc3[{length}];A+(A-hl2[{length}]);hl2[{length}];close>B and close[1]>B[1];close<C and close[1]<C[1]",
    5170: "!ta.sma(close,{fast});!ta.sma(close,{slow});!ta.sma(close,{filter_length});!ta.crossover(close,B);!ta.crossover(close,A);!ta.crossunder(close,B);!ta.crossunder(close,A);D or (E and A>=B);F or (G and A<=B);ta.crossover(close,C);ta.crossunder(close,C)",
    5631: "!ta.highest(close,{length});!ta.lowest(close,{length});(A+B)/2;B+(A-B)*0.786;B+(A-B)*0.618;A-(A-B)*0.618;A-(A-B)*0.786",
    22204: "ta.sma(volume*volume*(close-open)/(close+open)*100,{length})/ta.sma(volume,{length})",
    33454: "!ta.highest(high,{length});!ta.lowest(low,{length});100*(close-B)/(A-B);ta.sma(C,{smooth});ta.sma(D,{smooth});ta.crossover(E,20);ta.crossunder(E,80)",
    62141: "close*(1-{percent}/100);A[{length}];close<B",
    80190: "ta.sma(open,{length});ta.sma(close,{length});ta.crossover(B,A);ta.crossunder(B,A)",
    80815: "volume/(high-low);ta.sma(A,{length});!ta.stdev(A,{length});B+C*{inner};B-C*{inner};B+C*{outer};B-C*{outer}",
    134919: "high-low;ta.sma(A,{length});!ta.stdev(A,{length});B+C*{inner};B-C*{inner};B+C*{outer};B-C*{outer}",
    82765: "ta.sma(close,{length});!ta.stdev(close,{length})*{multiplier};A+B*0.382;A+B*0.618;A+B;A-B*0.382;A-B*0.618;A-B",
    84298: "close-ta.sma(close,{length});math.round(math.abs(A)*1000000000)<math.round(math.abs(A[1])*1000000000);ta.crossover(A,0);ta.crossunder(A,0)",
    84456: "(close-ta.lowest(low,{length}))/{length};(ta.highest(high,{length})-close)/{length};(A+B)/2",
    87985: "!ta.sma(close,{short});!ta.sma(close,{medium});close-A;B-A;ta.sma(close,{long})-B",
    89311: "ta.sma(close,{length});!ta.stdev(close,{length})*{multiplier};A+B;A-B;A+2*B;A-2*B;close[1]<A and close>A;close[1]>A and close<A;close[1]<C and close>C;close[1]>D and close<D",
    92486: "!math.min(close,open)-low;!high-math.max(close,open);!high-low;!A/C>0.4 and A>B;!ta.lowest(low,{length});D and low==E and C>=C[1];D and low==E and not (C>=C[1]);volume>ta.sma(volume[1],{volume_length})*{volume_factor}",
    96337: "ta.sma(hl2,{jaw});ta.sma(hl2,{teeth});ta.sma(hl2,{lips});C<B and B<A and close[1]<B[1] and close>B;C>B and B>A and close[1]>B[1] and close<B",
    96770: "ta.highest(high,{length})*(1-{percent}/100);ta.lowest(low,{length})*(1+{percent}/100);ta.crossover(close,B);ta.crossunder(close,A)",
    107446: "!ta.lowest(low,{length});!ta.highest(high,{length})-A;A+0.382*B;A+0.5*B;A+0.618*B;ta.crossover(close,E);ta.crossunder(close,C)",
    109550: "ta.sma(math.abs(ta.change(close)),{length});ta.sma(A,{smooth})",
    115280: "ta.sma(high>high[1] ? high-high[1] : 0,{length});ta.sma(low<low[1] ? low-low[1] : 0,{length});(A+B)/2",
    117857: "high[1]>high and high[1]>high[2];low[1]<low and low[1]<low[2]",
    118917: "!ta.lowest(low,{length});100*(close[1]-A)/(ta.highest(high,{length})-A);ta.sma(B[1],3);B-C",
    122818: "!100*(high-low)/high;!ta.sma(A,{length});ta.sma(A,{smooth});B*{upper};B*{middle};B*{lower}",
    127051: "!math.log(close/close[1])*10000;ta.stdev(A,{fast})*math.sqrt({annualization})/100;ta.stdev(A,{slow})*math.sqrt({annualization})/100;ta.crossover(B,C);ta.crossunder(B,C)",
    132141: "ta.sma(hl2,{length});!ta.highest(high,{short})-ta.lowest(low,{short});!ta.highest(high,{medium})-ta.lowest(low,{medium});!ta.highest(high,{long})-ta.lowest(low,{long});A+B;A+C;A+D;A-B;A-C;A-D",
    133523: "ta.roc(volume,{length});ta.sma(A,{smooth})",
    133650: "ta.highest(close,{length});ta.lowest(close,{length});(A+B)/2;high[1]>=A[1] and high<A;low[1]<=B[1] and low>B;ta.crossover(close,C);ta.crossunder(close,C)",
    1266: "ta.change(close);A>={positive_delta};A<=-{negative_delta}",
    657: "hlc3[{length}];!high[{length}]-low[{length}];A+B;A-B",
    84714: "ta.highest(volume,{length});volume==A",
    115093: "volume[1];volume>A*{multiple}",
    113675: "!ta.wma(2*ta.wma(hl2,{fh})-ta.wma(hl2,{fast}),{fr});!ta.wma(2*ta.wma(hl2,{sh})-ta.wma(hl2,{slow}),{sr});A-B",
    80555: "!close>open ? 1 : (close<open or low<high ? 0 : na);!4*A[{twice}]+2*A[{spacing}]+A;B==7;B==0;B==4;B==2;B==1;B==3;B==5;B==6",
    2026: "((ta.sma(high,5)+ta.stdev(high,5)*{multiplier})+(ta.sma(high,8)+ta.stdev(high,8)*{multiplier})+(ta.sma(high,13)+ta.stdev(high,13)*{multiplier})+(ta.sma(high,21)+ta.stdev(high,21)*{multiplier})+(ta.sma(high,34)+ta.stdev(high,34)*{multiplier})+(ta.sma(high,55)+ta.stdev(high,55)*{multiplier})+(ta.sma(high,89)+ta.stdev(high,89)*{multiplier})+(ta.sma(high,144)+ta.stdev(high,144)*{multiplier}))/8;((ta.sma(low,5)-ta.stdev(low,5)*{multiplier})+(ta.sma(low,8)-ta.stdev(low,8)*{multiplier})+(ta.sma(low,13)-ta.stdev(low,13)*{multiplier})+(ta.sma(low,21)-ta.stdev(low,21)*{multiplier})+(ta.sma(low,34)-ta.stdev(low,34)*{multiplier})+(ta.sma(low,55)-ta.stdev(low,55)*{multiplier})+(ta.sma(low,89)-ta.stdev(low,89)*{multiplier})+(ta.sma(low,144)-ta.stdev(low,144)*{multiplier}))/8",
    91278: "1000000/ta.sma(1000000/close[1],{length});1000000/ta.sma(1000000/A,{length});1000000/ta.sma(1000000/B,{length});1000000/ta.sma(1000000/C,{length});1000000/ta.sma(1000000/D,{length});1000000/ta.sma(1000000/E,{length});6000000/(1000000/A+1000000/B+1000000/C+1000000/D+1000000/E+1000000/F);ta.crossover(math.min(A,B,C),math.max(D,E,F));ta.crossunder(math.min(A,B),math.max(C,D))",
    4293: "!ta.lowest(open,{long});!ta.highest(close,{long});!ta.lowest(open,{short});!ta.highest(close,{short});A+(B-A)*0;A+(B-A)*0.114;A+(B-A)*0.236;A+(B-A)*0.382;A+(B-A)*0.5;A+(B-A)*0.618;A+(B-A)*0.786;A+(B-A)*1;C+(D-C)*0;C+(D-C)*0.114;C+(D-C)*0.236;C+(D-C)*0.382;C+(D-C)*0.5;C+(D-C)*0.618;C+(D-C)*0.786;C+(D-C)*1",
    4583: "!ta.lowest(low,{short});!ta.highest(high,{short});A+(B-A)*0.618;A+(B-A)*0.382;!ta.lowest(low,{medium});!ta.highest(high,{medium});E+(F-E)*0.618;E+(F-E)*0.382;!ta.lowest(low,{long});!ta.highest(high,{long});I+(J-I)*0.618;I+(J-I)*0.382",
    129443: "ta.sma(close,{length});!ta.stdev(close,{length})*{multiplier};A+B;A-B;ta.crossover(close,D);ta.crossunder(close,C)",
    101134: "ta.sma(high-math.max(close,open),{length});ta.sma(math.abs(close-open),{length});ta.sma(math.min(close,open)-low,{length})",
    130635: "!math.abs(close[1]-open[1])*{factor}<=math.abs(close-open);A and close[1]<open[1] and close>open[1];A and close[1]>open[1] and close<open[1];close[1]<=ta.lowest(close,{length});close[1]>=ta.highest(close,{length});B and D;C and E",
}


def study(i, d):
    if i == 117857 and d["length"] == 5:
        return ";".join(
            " and ".join(f"{key}[2]{op}{key}[{j}]" for j in (0, 1, 3, 4))
            for key, op in (("high", ">"), ("low", "<"))
        )
    if i == 113675:
        for key in ("fast", "slow"):
            d[key[0] + "h"] = max(1, d[key] // 2)
            d[key[0] + "r"] = int(d[key] ** 0.5)
    if i == 80555:
        d["twice"] = 2 * d["spacing"]
    return STUDIES[i].format(**d)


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
                # The two v6 extrema studies require full windows.
                if case["id"] not in (84714, 133650):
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


def check_sparse_signals(archive, datasets):
    """Compare every closed row of the four discovery signals, including warm-up."""
    import pandas as pd
    from tools.discover_indicators import MARKETS, candidate, evaluate

    targets = {84714, 89311, 107446, 129443}
    selected = {name: source for name, source in sources.items() if source["script_id"] in targets}
    if {s["script_id"] for s in selected.values()} != targets:
        raise ValueError("Missing signal study")
    plans = {n: candidate(pine.archived(archive, s)) for n, s in selected.items()}
    for key in (*MARKETS, "BNB_USDT-1d", "SOL_USDT-1d"):
        rows = json.loads((datasets / (key + ".json")).read_text())[:-1]
        bars = pd.DataFrame(rows, columns=["time", *tv.BARS])
        bars.index = pd.to_datetime(bars.pop("time"), unit="ms", utc=True)
        if bars.empty or not bars.index.is_monotonic_increasing or not bars.index.is_unique:
            raise ValueError(f"Invalid timestamps for {key}")
        for name, source in selected.items():
            expected = evaluate(bars, plans[name])[source["plot"]]
            actual = tv.calculate(name, bars, {})[source["output"]]
            if (
                not expected.index.equals(actual.index)
                or expected.isna().any()
                or actual.isna().any()
            ):
                raise ValueError(f"Incomplete signal for {name} on {key}")
            if not expected.eq(actual).all() or actual.nunique() != 2:
                raise ValueError(f"Signal mismatch or missing transitions for {name} on {key}")
            print(f"{key} {name} {len(actual)} bars {int(actual.sum())} events")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument(
        "--datasets", type=Path, help="Also replay discovery markets from this directory"
    )
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Require full-history group C checks on five local datasets",
    )
    args = parser.parse_args()
    if args.extended and not args.datasets:
        parser.error("--extended requires --datasets")
    if args.datasets:
        check_archive(args.archive, args.datasets)
        if args.extended:
            check_sparse_signals(args.archive, args.datasets)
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
