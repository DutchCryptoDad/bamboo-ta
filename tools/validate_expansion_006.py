"""Review archive identity, independent numerical formulas and PineTS studies locally."""

import argparse
import hashlib
from pathlib import Path
import tempfile
import sys
import json

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import (
    validate_pine as pine,
    validate_tradingview as tv,
    validation_levels as levels,
    expansion_006_reference as oracle,
)

SOURCES = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-006/sources.json").read_text()
)
# Calculation-only studies. Explicit recurrences distinguish Pine seeds from engine defaults.
HEADER = """//@version=6
indicator("Expansion verification", precision=12)
firstEma(x,n) =>
    float y = na
    y := na(x) ? y[1] : na(y[1]) ? x : y[1] + (x-y[1])*2/(n+1)
    y
triple(x,n,f) =>
    u = firstEma(x,n)
    v = firstEma(u,n)
    w = firstEma(v,n)
    j = firstEma(w,n)
    k = firstEma(j,n)
    m = firstEma(k,n)
    math.pow(1+f,3)*w-3*f*math.pow(1+f,2)*j+3*f*f*(1+f)*k-math.pow(f,3)*m
direction(a,b) =>
    float d = 0.0
    d := a ? 1 : b ? -1 : nz(d[1])
    d
"""
# Semicolon-separated expressions correspond to A, B, ... in each isolated study.
# Prefix an intermediate value with ! to keep it out of the public output map.
STUDIES = {
    "goertzel": "realPart;imagPart;realPart*realPart+imagPart*imagPart;2*math.pi*math.atan(realPart/imagPart)",
    "fractal_dimension_index": "1+math.log(2*path)/math.log(2*{length})",
    "r_squared_trend_strength": "math.pow(ta.correlation(hl2,bar_index,{length}),2);!direction(ta.crossover(A,{lower}),ta.crossunder(A,{upper}));B>0;!triple(close,{smooth},{factor});direction(C and D>D[1],C and D<D[1]);E>0 and E[1]<0;E<0 and E[1]>0",
    "hilbert_transformer": "!0.707*2*math.pi/{highpass};!(math.cos(A)+math.sin(A)-1)/math.cos(A);!@(1-B/2)*(1-B/2)*(close-2*close[1]+close[2])+2*(1-B)*nz(C[1])-math.pow(1-B,2)*nz(C[2]);!math.exp(-1.414*3.14155926/{lowpass});!2*D*math.cos(1.414*math.pi/{lowpass});!@(1-E+D*D)*(C+nz(C[1]))/2+E*nz(F[1])-D*D*nz(F[2]);!@math.max(nz(math.abs(F)),0.991*nz(G[1]));F/G;!H-nz(H[1]);!@math.max(nz(math.abs(I)),0.991*nz(J[1]));!I/J;!math.exp(-1.414*3.1415926/10);!2*L*math.cos(1.414*math.pi/10);@(1-M+L*L)*(K+nz(K[1]))/2+M*nz(N[1])-L*L*nz(N[2])",
    "macd_as": "!firstEma(close,{fast})-firstEma(close,{slow});A-firstEma(A,{signal});firstEma(B,{signal})",
    "webbys_rsi": "100*(low-firstEma(close,{length}))/close;A>0?A:na;math.max(0,nz({average}(A,{smooth})))",
    "redk_relative_dual_roc": "ta.wma(ta.roc(hlc3,{fast})/{fast},{smooth});ta.wma(ta.roc(hlc3,{slow})/{slow},{smooth})",
    "median_macd": "!ta.percentile_nearest_rank(close,{length},50);firstEma(A,{fast})-firstEma(A,{slow});firstEma(B,{signal});B-C",
    "rsi_bands": "!firstEma(ohlc4,{length});!ta.atr({length});A-3*B;A-B;A;A+B;A+3*B",
    "volatility_adjusted_ewma": "!2/(1+{length}*(1+{factor}*ta.atr({atr_length})/close));!@na(B[1])?close:B[1]+A*(close-B[1]);ta.sma(nz(B),{smooth})*(math.sum(na(B)?1:0,{smooth})==0?1:na);direction(C>C[1],C<C[1])",
    "normalized_jurik_moving_average": "!firstEma(close,{length});(A-ta.sma(A,{window}))/ta.stdev(A,{window});ta.crossover(B,0);ta.crossunder(B,0)",
    "adaptive_price_zone_oscillator": "!firstEma(hlc3,{smooth});!{threshold}*firstEma(math.abs(ta.change(hlc3)),{length});direction(hlc3>A[1]+B[1],hlc3<A[1]-B[1]);ta.crossover(C,0);ta.crossunder(C,0)",
    "cvd_divergence_volume_profile": "ta.cum(volume*(close-open));ta.highest(high,math.min(bar_index+1,{profile}));ta.lowest(low,math.min(bar_index+1,{profile}));@volume==ta.highest(volume,math.min(bar_index+1,{profile}))?close:D[1];ta.sma(close,{trend_length});!ta.highest(high,math.min(bar_index+1,{divergence}));!ta.lowest(low,math.min(bar_index+1,{divergence}));!ta.highest(A,math.min(bar_index+1,{divergence}));!ta.lowest(A,math.min(bar_index+1,{divergence}));!math.min(math.abs(close-B),math.abs(close-C),math.abs(close-D))/close<{threshold};J and close>E and low<nz(G[1]) and A>nz(I[1]);J and close<E and high>nz(F[1]) and A<nz(H[1])",
    "rsi_normalized_fisher": "ta.rsi(close,{length});ta.sma(A,{smooth});!ta.highest(high,math.min(bar_index+1,{fisher_length}));!ta.lowest(low,math.min(bar_index+1,{fisher_length}));!@0.33*(2*(hl2-D)/(C-D)-1)+0.67*nz(E[1]);(1+E)*50;!ta.crossover(A,B) and F<{oversold};!ta.crossunder(A,B) and F>{overbought};G and A<{oversold} and B<{oversold};G and A>{oversold} and A<50;H and A>{overbought} and B>{overbought};H and A<{overbought} and A>50",
    "parkinson_volatility": "!100000*math.log(high/low);!math.sqrt(ta.sma(A*A,{length})/(4*math.log(2)));{normalized}",
    "garman_klass_yang_zhang": "!math.pow(math.log(high/low),2)/2;!2*math.log(2)-1;{estimate}",
    "volatility_cone": "!ta.stdev(100000*math.log(close/close[1]),{length})*{z}*math.sqrt({horizon});firstEma(close*math.exp(A/100000),{smooth});firstEma(close*math.exp(-A/100000),{smooth})",
    "autocorrelation": "ta.correlation(close,close[{lag}],{length})",
    "rsi_chop_filter": "ta.rsi(close,{length});A>40 and A<60;A>45 and A<55;A<30;A>70;ta.crossover(A,30);ta.crossunder(A,70)",
    "normalized_volume_pressure": "!volume/firstEma(volume,{length});!close-low;!high-close;firstEma(A*B/firstEma(B,{length}),{smooth});firstEma(A*C/firstEma(C,{length}),{smooth});D-E",
    "pi_cycle_top": "2*ta.sma(close,{slow});ta.sma(close,{fast});ta.crossover(B,A)",
    "strat_candles": "high<high[{lag}] and low>low[{lag}];high>high[{lag}] and low<low[{lag}];high>high[{lag}] and low>low[{lag}];high<high[{lag}] and low<low[{lag}]",
    "mean_deviation_detector": "!ta.sma(close,{fast})+firstEma(close,{slow});100*(close*2/A-1)",
    "williams_pro_go": "ta.sma(close-open,{length});ta.sma(open-close[1],{length})",
    "absorption_bubbles": "volume/ta.stdev(volume,{length});A>={threshold} and hl2<=math.min(open,close);A>={threshold} and hl2>=math.max(open,close)",
    "redk_slow_smooth_average": "ta.wma(ta.wma(ta.wma(close,{one}),{two}),{three});!A>A[1];B and not B[1];B[1] and not B",
    "smooth_and_lazy_moving_average": "!ta.wma(close,{window});!ta.stdev(close,{window})*{multiplier};!close>A+B?A+B:close<A-B?A-B:close;ta.wma(ta.wma(C,{length}),{smooth});!D>D[1];E and not E[1];E[1] and not E",
    "volatility_compression_breakout": "ta.sma(close,{length});A+{multiplier}*ta.atr(14);A-{multiplier}*ta.atr(14);B+ta.stdev(close,{length});C-ta.stdev(close,{length});!firstEma(close,{trend_length});high>D and close>F and close[1]<=F[1];low<E and close<F and close[1]>=F[1]",
    "trendilo_lsma": "!firstEma(hl2,{smooth});(ta.linreg(A,{length},0)+ta.hma(A,{hull}))/2;ta.change(B)",
    "luminous_mean_reversion_channels": "!nz(ta.atr({length}))*{multiplier};!@na(B[1])?close:close-B[1]>A?B[1]+A:B[1]-close>A?B[1]-A:B[1];!@B!=B[1]?A:nz(C[1]);B+C;B;B-C;ta.crossover(close,F);ta.crossunder(close,D)",
    "stocashi": "!ta.rsi(close,{length});!ta.sma(ta.stoch(A,A,A,{window}),{smooth})-50;!ta.sma(B,{signal});(B[1]+C[1])/2;math.max(B,D,(B+C)/2);math.min(B,D,(B+C)/2);(B+C)/2",
    "hull_trend_continuation": "ta.hma(hl2,{length});ta.hma(close,{fast});A+{multiplier}*ta.stdev(hl2,{length});A-{multiplier}*ta.stdev(hl2,{length});C+{multiplier}/{reduction}*ta.stdev(C,{length});C-{multiplier}/{reduction}*ta.stdev(C,{length});D+{multiplier}/{reduction}*ta.stdev(D,{length});D-{multiplier}/{reduction}*ta.stdev(D,{length});A>A[1] and close>B and close[1]<=B[1];A<A[1] and close<B and close[1]>=B[1]",
    "momentum_bias_index": "!10000000*ta.change(close,{length})/firstEma((high-low)*100000,{length});math.max(ta.hma(math.sum(math.max(A,0),{bias}),{smooth}),0);math.max(ta.hma(math.sum(math.max(-A,0),{bias}),{smooth}),0);!math.avg(B,C);firstEma(D,{window})+{multiplier}*ta.stdev(D,{window});ta.crossunder(C,C[1]) and C>E and C>B;ta.crossunder(B,B[1]) and B>E and B>C",
    "momentum_weighted_bands": "!ta.rsi(close,{length});!firstEma(A-firstEma(A,{length}),{length});!bar_index<{length}+{window}?na:{minimum}+({maximum}-{minimum})*ta.percentrank(B,{window})/100;!firstEma(close,{basis_length});!C*ta.stdev(D,{deviation_length});D+E;D;D-E;direction(close>F,close<H)",
    "uhl_ma_crossover": "!ta.variance(close,{length})*{multiplier};!ta.sma(close,{length});@na(B)?na:na(C[1])?close:math.pow(B-C[1],2)>A?B-A/(B-C[1]):C[1];@na(D[1])?close:math.pow(close-D[1],2)>A?close-A/(close-D[1]):D[1];ta.crossover(D,C);ta.crossunder(D,C)",
}


def study(name, params):
    case = oracle.CASES[name]
    d = {**case["defaults"], **params}
    if name == "redk_slow_smooth_average":
        n = d["length"]
        mid = round(n / 3)
        last = (n - mid) // 2
        d.update(one=n - mid - last, two=mid, three=last)
    if name == "webbys_rsi":
        d["average"] = "firstEma" if d["exponential"] else "ta.sma"
    if name == "parkinson_volatility":
        n = d["length"]
        d["normalized"] = (
            f"!ta.lowest(B,math.max(1,math.min(bar_index-{n}+2,{n})));!ta.highest(B,math.max(1,math.min(bar_index-{n}+2,{n})));D>C?(B-C)/(D-C):na"
            if d["normalize"]
            else "B/100000"
        )
    if name == "garman_klass_yang_zhang":
        d["estimate"] = (
            "math.sqrt(ta.sma(A,{length})+(math.pow(open-close,2)+math.sum(math.pow(open[1]-close,2)-B*math.pow(close-close[1],2),{length}-1))/{length})"
            if d["pine_variant"]
            else "math.sqrt(ta.sma(A+math.pow(math.log(open/close[1]),2)-B*math.pow(math.log(close/open),2),{length}))"
        ).format(**d)
    code = HEADER
    if name == "goertzel":
        code += """angle = 2*math.pi/{period}
float prev = 0
float old = 0
for j = 1 to {length}
    value = close[j]+2*math.cos(angle)*prev-old
    old := prev
    prev := value
realPart = math.cos(angle)*prev-old
imagPart = math.sin(angle)*prev
""".format(**d)
    if name == "fractal_dimension_index":
        code += """spread = ta.highest(close,{length})-ta.lowest(close,{length})
float path = 0
for j = 1 to {length}-1
    path := path + math.sqrt(math.pow((close[j]-close[j-1])/spread,2)+1.0/({length}*{length}))
""".format(**d)
    labels = iter(case["outputs"])
    for j, item in enumerate(STUDIES[name].format(**d).split(";")):
        var = chr(65 + j)
        expr = item.lstrip("!@")
        if "@" in item:
            code += f"float {var} = na\n{var} := {expr}\n"
        else:
            code += f"{var} = {expr}\n"
        if not item.startswith("!"):
            label = next(labels)
            value = (
                var + " ? 1 : 0"
                if label in case["signals"]
                and label
                not in ("vaewma_direction", "apzo_trend", "mwb_direction", "rst_direction")
                else var
            )
            code += f'plot({value},"{label}")\n'
    assert not list(labels)
    return code


def validate(name, bars, runtime, root):
    case = oracle.CASES[name]
    src = dict(
        archive_sha256=SOURCES[name]["sha256"],
        runner=tv.sha(pine.PROJECT / "pinets.cjs"),
        version=pine.VERSIONS["pinets"],
        oracle=tv.sha(Path(oracle.__file__)),
    )
    passed = True
    for alt in (False, True):
        key = name + ("_alt" if alt else "")
        params = case["alternate"] if alt else {}
        spec = dict(
            id=key,
            name=name,
            params=params,
            outputs={col: col for col in case["outputs"]},
            signals=case["signals"],
            new_indicator=True,
            decimals=12,
        )
        code = study(name, params)

        def form(data):
            return oracle.reference(data, name, alt)

        def run(data):
            return pine.execute(data, "pinets", runtime, case["outputs"], code)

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


def check_archive(archive):
    """Compare one directly recoverable source plot per supported graph on closed BTC bars."""
    import pandas as pd
    from tools.discover_indicators import candidate, replay

    data = json.loads((tv.ROOT / "bamboo_ta/data/BTC_USDT-1d.json").read_text())
    bars = pd.DataFrame(data[:-1], columns=["time", *tv.BARS])
    bars.index = pd.to_datetime(bars.pop("time"), unit="ms", utc=True)
    for name, source in SOURCES.items():
        text = pine.archived(archive, source)
        if "anchor" not in source:
            continue
        label, column = source["anchor"]
        plan = candidate(text)
        if plan["omitted"]:
            raise ValueError(f"Incomplete graph for {name}")
        expected = replay(plan, candidate(text, optimize=False), bars)[0][label].iloc[-400:]
        actual = tv.calculate(name, bars, {})[column].iloc[-400:]
        metric = tv.compare(
            expected,
            actual,
            profile="external",
            decimals=12,
            new_indicator=True,
            exact=column in oracle.CASES[name]["signals"],
        )
        if (
            metric["status"] != "MATCH"
            or actual.nunique() < 2
            or not actual.index.equals(expected.index)
        ):
            raise ValueError(f"Archive mismatch {name} {column} {metric}")
        print(f"Archive {name} {column} matched", flush=True)


def main():
    from concurrent.futures import ThreadPoolExecutor

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument(
        "--output", type=Path, help="Fresh directory outside the checkout for evidence"
    )
    args = parser.parse_args()
    if set(STUDIES) != set(SOURCES) or set(SOURCES) != set(oracle.CASES):
        parser.error("Incomplete study coverage")
    check_archive(args.archive)
    bars = oracle.market()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if args.output:
            root = args.output.resolve()
            if root.is_relative_to(tv.ROOT):
                parser.error("Keep review files outside the checkout")
            root.mkdir(parents=True)
        with ThreadPoolExecutor(4) as pool:
            results = list(
                pool.map(lambda name: validate(name, bars, args.pinets.resolve(), root), STUDIES)
            )
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
