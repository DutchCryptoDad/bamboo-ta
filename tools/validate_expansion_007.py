"""Review archive identity, independent numerical formulas and PineTS studies locally."""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import expansion_007_reference as oracle
from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools import validation_levels as levels

SOURCES = json.loads(
    (tv.ROOT / "projects/pine-script-indicator-expansion-007/sources.json").read_text()
)
# Calculation-only studies. Explicit recurrences distinguish Pine seeds from engine defaults.
HEADER = """//@version=6
indicator("Expansion verification", precision=12)
firstEma(x,n) =>
    float y = na
    y := na(x) ? y[1] : na(y[1]) ? x : y[1] + (x-y[1])*2/(n+1)
    y
direction(a,b) =>
    float d = 0.0
    d := a ? 1 : b ? -1 : nz(d[1])
    d
"""
# Semicolon-separated expressions correspond to A, B, ... in each isolated study.
# Prefix an intermediate value with ! to keep it out of the public output map.
STUDIES = {
    "twin_range_filter": "!math.abs(ta.change(close));!(firstEma(firstEma(A,{fast}),2*{fast}-1)*{fast_factor}+firstEma(firstEma(A,{slow}),2*{slow}-1)*{slow_factor})/2;@math.min(math.max(nz(C[1]),close-B),close+B);!direction(C>C[1],C<C[1]);!direction(close>C and D>0 and A>0,close<C and D<0 and A>0);E>0 and E[1]<0;E<0 and E[1]>0",
    "volume_adjusted_schaff_trend_cycle": "!(firstEma(close,{fast})-firstEma(close,{slow}))*volume/ta.sma(volume,{volume_length});!ta.lowest(A,math.min({length},bar_index+1));!ta.highest(A,math.min({length},bar_index+1));!@C>B?100*(A-B)/(C-B):nz(D[1]);!firstEma(D,{length});!ta.lowest(E,math.min({length},bar_index+1));!ta.highest(E,math.min({length},bar_index+1));!@G>F?100*(E-F)/(G-F):nz(H[1]);@na(I[1])?H:I[1]+{factor}*(H-I[1])",
    "triple_smoothed_signals": "firstEma(firstEma(firstEma(close,{length}),{length}),{length});firstEma(A,{signal});ta.crossover(A,B);ta.crossunder(A,B)",
    "jon_andersen_standard_error_bands": "!ta.linreg(hl2,{length},0);!ta.linreg(hl2,{length},1);!bar_index>{length}?A:na;!bar_index>{length}?math.sqrt(math.max(0,math.pow(ta.stdev(hl2,{length}),2)*{length}-math.pow(A-B,2)*{length}*({length}*{length}-1)/12)/({length}-2)):na;ta.sma(C,{smooth});E+2*ta.sma(D,{smooth});E-2*ta.sma(D,{smooth});E>E[1] and E[1]<E[2];E<E[1] and E[1]>E[2]",
    "ehlers_price_radio": "ta.change(close,{delay});!ta.highest(math.abs(A),math.max(1,math.min(4,bar_index-{delay}+1)));!math.max(1,math.min({length},bar_index-{delay}+1));ta.sma(B,{length});-D;ta.sma(math.max(ta.lowest(A,C),math.min(ta.highest(A,C),10*A)),{length})",
    "smart_money_interest_index": "!ta.nvi;!ta.pvi;!ta.rsi(A-firstEma(A,255),{flow});!ta.rsi(B-firstEma(B,255),{flow});!math.sum(C/D,{length});E/ta.highest(E,math.max(1,math.min({span},bar_index-{flow}-{length}+2)));ta.crossover(F,{threshold});ta.crossunder(F,{threshold})",
    "trend_magic_enhanced": "!ta.sma(ta.tr(true),{period})*{factor};!ta.cci(close,{length});@B>=0?math.max(nz(C[1]),low-A):math.min(nz(C[1]),high+A);direction(ta.crossover(low,C),ta.crossunder(high,C))",
    "super_smoother_ma_oscillator": "!1.414*3.14159/{length};!math.exp(-A);!2*B*math.cos(A);!@(1-C+B*B)*(close+nz(close[1]))/2+C*nz(D[1])-B*B*nz(D[2]);firstEma(D,{fast})-firstEma(D,{slow});firstEma(E,{signal});E-F;!ta.atr(20)*{threshold};ta.crossover(E,F) and G>H;ta.crossunder(E,F) and G< -H",
    "adx_divergence_gap_monitor": "!ta.change(high);!-ta.change(low);!ta.rma(bar_index==0?na:ta.tr(true),{length});!100*ta.rma(A>B and A>0?A:0,{length})/C;!100*ta.rma(B>A and B>0?B:0,{length})/C;ta.rma(100*math.abs(D-E)/(D+E),{length});D;E;!math.max(ta.change(D),ta.change(E));!F-firstEma(F,{smooth})>5;I>{threshold} or (F[1]<14 and I>15);J and F-D>=20 and D<14 and E>E[1];J and F-E>=25 and E<14 and D>D[1]",
    "adaptive_connors_rsi": "!@close==close[1]?0:close>close[1]?math.max(0,nz(A[1]))+1:math.min(0,nz(A[1]))-1;(ta.rsi(close,{length})+ta.rsi(A,{streak})+ta.percentrank(ta.roc(close,1),{period}))/3;(B-ta.sma(B,{span}))/ta.stdev(B,{span});math.abs(C)>{threshold};direction(B>(D?65:70),B<(D?35:30))",
    "price_heat_meter": "!math.min(bar_index+1,{length});!ta.highest(high,A);!ta.lowest(low,A);100*(close-C)/(B-C);@high[1]==B[1] and high<B?D:E[1];@low[1]==C[1] and low>C?D:F[1]",
    "stochastic_candles": "{grid}",
    "bias_and_sentiment_strength": "!firstEma(close,12)-firstEma(close,26);2*(A-firstEma(A,9));!ta.rsi(close,14);(C==100 or C==0?C:C-50)/5;!ta.sma(ta.stoch(close,high,low,21),14);(E-ta.sma(E,14))*0.15;0.6*(ta.sma(hl2,5)-ta.sma(hl2,34));ta.rma(hl2,5)-ta.rma(hl2,13);ta.vwma(hlc3,{volume_length})-ta.sma(hlc3,{volume_length})",
    "momentum_trail_oscillator": "!ta.change(ta.hma(close,int({length}/3)));100*firstEma(firstEma(A,{length}),{length})/firstEma(firstEma(math.abs(A),{length}),{length});!ta.wma(B,2);!ta.hma(math.abs(ta.change(B)),5)*{width};@ta.wma(not na(D) and (C+D<nz(E[1]) or B[1]>nz(E[1]))?C+D:nz(E[1]),15);@ta.wma(not na(D) and (C-D>nz(F[1]) or B[1]<nz(F[1]))?C-D:nz(F[1]),15);@na(G[1])?1:G[1]<0 and B>E?1:G[1]>0 and B<F?-1:G[1];ta.crossunder(B,40);ta.crossover(B,-40)",
    "liquidity_pools": "!ta.pivothigh(high,{depth},{depth});!ta.pivotlow(low,{depth},{depth});@na(A)?C[1]:A;@na(B)?D[1]:B;ta.crossover(high,C);ta.crossunder(low,D)",
    "fair_value_gap_detector": "!close-open;!high[1]-low[1];!B>={width}*ta.atr({length});!math.abs(A[1])>0.7*B;low>high[2] and high>high[1] and C and (D or (A[1]>0 and A[2]>0));high<low[2] and low<low[1] and C and (D or (A[1]<0 and A[2]<0));@E?low:G[1];@F?high:H[1];!@E?1:low<=G?0:nz(I[1]);!@F?1:high>=H?0:nz(J[1]);I[1]==1 and I==0;J[1]==1 and J==0",
    "equal_high_low": "!math.abs(ta.change(high));!math.abs(ta.change(low));firstEma((A+B)/2,{length})*{tolerance};!A<C;!B<C;!ta.rsi(close,14);D and not D[1] and F>50+{threshold};E and not E[1] and F<50-{threshold}",
    "balanced_price_range": "!low>high[2];!high<low[2];!@A?high[2]:C[1];!@A?low:D[1];!@B?high:E[1];!@B?low[2]:F[1];!math.max(C,E);!math.min(D,F);!ta.barssince(B);!ta.barssince(A);!A and I<={limit} and H-G>={threshold};!B and J<={limit} and H-G>={threshold};nz(K[1],false);nz(L[1],false);M or N?G[1]:na;M or N?H[1]:na",
    "rsi_swing_indicator": "ta.rsi(close,{length});direction(A>={upper},A<={lower});!@B!=B[1]?high:math.max(high,nz(C[1],high));!@B!=B[1]?low:math.min(low,nz(D[1],low));B<0 and B[1]>0?C[1]:na;B>0 and B[1]<0?D[1]:na",
    "rsi_range_breakouts": "close>ta.sma(close,{span})?55:45;!ta.rsi(close,{length})-A;math.abs(B)<={width};B>{width};B< -{width};C[1] and not C",
    "volume_pressure_analysis": "!math.abs(close-open);A/ta.sma(A[1],{length});volume/ta.sma(volume[1],{length});B-C",
    "rolling_atr_bands": "!ta.atr({length})*{width};ta.rma(close+A,3);ta.rma(close-A,3);close>B;close<C;high>B and close<=B;low<C and close>=C",
    "pivot_price_change_rate": "!ta.pivothigh(high,{depth},{depth});!ta.pivotlow(low,{depth},{depth});excursion(-B,A,-high,{depth});excursion(A,B,low,{depth})",
    "delta_rsi_oscillator": "!ta.rsi(close,{length});fitSlope;fitError;firstEma(B,{signal});ta.crossover(B,0);ta.crossunder(B,0)",
    "obv_divergence": "@nz(A[1])+nz(math.sign(ta.change(close)))*volume;!firstEma(close,{span});!not na(ta.pivothigh(high,{depth},{depth})) and close[{depth}]>B;!not na(ta.pivotlow(low,{depth},{depth})) and close[{depth}]<B;divCheck(D,-low[{depth}],-A[{depth}],{limit}) and {depth}<{limit};divCheck(C,high[{depth}],A[{depth}],{limit}) and {depth}<{limit}",
    "adx_volatility_waves": "!ta.change(high);!-ta.change(low);!ta.rma(bar_index==0?na:A>B and A>0?A:0,{period});!ta.rma(bar_index==0?na:B>A and B>0?B:0,{period});ta.rma(C+D==0?0:100*math.abs(C-D)/(C+D),{period});!ta.stdev(close,{length})*{width}*(1+E*{factor}/100);!ta.sma(close,{length});ta.sma(G+F,{smooth});ta.sma(G-F,{smooth});H-I",
    "progressive_trend_tracker": "!math.min(bar_index+1,{fast});!math.min(bar_index+1,{slow});!ta.highest(ta.lowest(high,A),B);!ta.lowest(ta.highest(low,A),B);!math.min(bar_index+1,{span});ta.highest(variable(C,{length})-2*ta.stdev(C,{length}),E);ta.lowest(variable(D,{length})+2*ta.stdev(D,{length}),E)",
    "bollinger_ott_spread": "variable(close,{length});!2*ta.stdev(close,{length});!tracker(A+B,{period},{percent});!tracker(A-B,{period},{percent});C[2];D[2];E-F",
    "adaptive_money_flow_index": "flowValue;lowCluster;midCluster;highCluster;100*(A-B)/(D-B)",
    "redk_auto_stepping_ladder": "!math.min(bar_index+1,{length});!(ta.highest(high,A)+ta.lowest(low,A))/2;!stepFor(hlc3);hlc3>0.01?math.floor(B/C+0.5)*C:B;!2*math.pow(500,0.25)-1;ta.wma((hlc3*math.pow(E,4)+hlc3[1]*math.pow(E,3)+hlc3[2]*E*E+hlc3[3]*E+hlc3[4])/(1+E+E*E+math.pow(E,3)+math.pow(E,4)),3);!ta.atr({period})*{width};!@ta.change(D)!=0?G:H[1];D+H;D-H;ta.crossover(F,D);ta.crossunder(F,D)",
    "williams_fractal_trailing_stops": "regime>=0?longTrail:na;regime<=0?shortTrail:na;upFlip;downFlip",
    "divergence_weighted_supertrend": "side==1?longBand:shortBand;side;bullDiv;bearDiv;scale",
    "tweezers_and_kangaroo_tail": "pairOf(high,upperWick);pairOf(-low,lowerWick);ready and trend==1 and isTop and upperWick>=minWick and bodyHigh<=low+(high-low)/3;ready and trend==-1 and isBottom and lowerWick>=minWick and bodyLow>=high-(high-low)/3",
}


def study(name, params):
    case = oracle.CASES[name]
    d = {**case["defaults"], **params}
    if name == "stochastic_candles":
        parts = [
            f"firstEma(ta.stoch(close,high,low,{d['step'] * i}),{d['smooth']})"
            for i in range(1, d["windows"] + 1)
        ]
        d["grid"] = "(" + "+".join(parts) + ")/" + str(d["windows"])
    code = HEADER
    code += """
excursion(px,other,opposite,n) =>
    float base = na
    float level = na
    float ready = na
    candidate = ta.lowest(opposite,n)
    accept = not na(px) and (not na(other) or nz(ready[1])>0 or px>base[1])
    ready := accept ? 0 : not na(other) ? 1 : nz(ready[1])
    base := accept ? px : base[1]
    level := accept ? candidate : math.min(level[1],opposite)
    100*(base-level)/math.abs(base)
divCheck(flag,price,osc,n) =>
    last = ta.valuewhen(flag,price,1)
    prior = ta.valuewhen(flag,osc,1)
    timeBefore = ta.valuewhen(flag,bar_index,1)
    flag and price>last and osc<prior and bar_index-timeBefore<n
variable(x,n) =>
    u = math.sum(nz(math.max(0,ta.change(x))),9)
    v = math.sum(nz(math.max(0,-ta.change(x))),9)
    k = 2*nz(math.abs((u-v)/(u+v)))/(n+1)
    float y = 0.0
    y := nz(k*x)+(1-k)*nz(y[1])
    y
tracker(x,n,p) =>
    avg = variable(x,n)
    float lo = avg*(1-p/100)
    float hi = avg*(1+p/100)
    lo := avg>lo[1]?math.max(lo,lo[1]):lo
    hi := avg<hi[1]?math.min(hi,hi[1]):hi
    float side = 1
    side := nz(side[1],1)<0 and avg>hi[1]?1:nz(side[1],1)>0 and avg<lo[1]?-1:nz(side[1],1)
    stop = side>0?lo:hi
    stop*(avg>stop?1+p/200:1-p/200)
"""
    if name == "delta_rsi_oscillator":
        code += """
rsiSeries = ta.rsi(close,{length})
float total = 0
float weighted = 0
float square = 0
float den1 = 0
float den2 = 0
n = {window_size}
center = (n-1)/2.0
variance = (n*n-1)/12.0
for j = 0 to n-1
    t = center-j
    q = t*t-variance
    total += rsiSeries[j]
    weighted += t*rsiSeries[j]
    square += q*rsiSeries[j]
    den1 += t*t
    den2 += q*q
fitSlope = weighted/den1 + 2*center*square/den2
float ssq = 0
for j = 0 to n-1
    t = center-j
    ssq += math.pow(rsiSeries[j]-total/n-weighted*t/den1-square*(t*t-variance)/den2,2)
fitError = math.sqrt(ssq/n)/(total/n)
""".format(**d)
    if name == "redk_auto_stepping_ladder":
        code += """
stepFor(x) =>
    x<2?0.01:x<5?0.02:x<10?0.1:x<30?0.2:x<100?1:x<300?2:x<500?5:x<1000?10:x<2000?20:x<5000?50:x<10000?100:x<20000?200:x<50000?500:1000
"""
    if name == "williams_fractal_trailing_stops":
        code += """
bool ph = false
bool pl = false
ph := high[{depth}]>=ta.highest(high,2*{depth}+1) and not ph[1]
pl := low[{depth}]<=ta.lowest(low,2*{depth}+1) and not pl[1]
float shortTrail = na
float longTrail = na
float regime = 0
float hi = na
float lo = na
hi := ph?high[{depth}]:math.max(high,nz(hi[1],high))
lo := pl?low[{depth}]:math.min(low,nz(lo[1],low))
aLong = ta.valuewhen(pl,low[{depth}],0)*(1-{buffer}/100)
aShort = ta.valuewhen(ph,high[{depth}],0)*(1+{buffer}/100)
tmpLong = math.max(aLong,nz(longTrail[1],aLong))
tmpShort = math.min(aShort,nz(shortTrail[1],aShort))
downFlip = nz(regime[1])>=0 and close<tmpLong
upFlip = nz(regime[1])<=0 and close>tmpShort and not downFlip
regime := upFlip?1:downFlip?-1:nz(regime[1])
longTrail := upFlip and regime[1]<0?lo*(1-{buffer}/100):tmpLong
shortTrail := downFlip and regime[1]>0?hi*(1+{buffer}/100):tmpShort
""".format(**d)
    if name == "divergence_weighted_supertrend":
        code += """
avg = ta.sma(math.abs(close-open),6)
osc = firstEma(math.sum(avg==0?0:(close-open)/avg,6)*100/12,7)
bearDiv = divCheck(not na(ta.pivothigh(osc,{depth},{depth})),high[{depth}],osc[{depth}],1000000)
bullDiv = divCheck(not na(ta.pivotlow(osc,{depth},{depth})),-low[{depth}],-osc[{depth}],1000000)
float longBand = na
float shortBand = na
float side = 0
prior = nz(side[1])
side := prior<=0 and close>nz(shortBand[1],hl2)?1:prior>=0 and close<nz(longBand[1],hl2)?-1:prior
float kind = 0
kind := bullDiv?1:bearDiv?-1:side!=prior?0:nz(kind[1])
age = ta.barssince(bullDiv or bearDiv)
scale = {factor}*(kind!=0 and kind==-side and side==prior and age<=200?1-{sensitivity}:1)
stepWidth = ta.atr({length})*scale
longBand := side==1?math.max(hl2-stepWidth,nz(longBand[1],hl2-stepWidth)):hl2-stepWidth
shortBand := side==-1?math.min(hl2+stepWidth,nz(shortBand[1],hl2+stepWidth)):hl2+stepWidth
""".format(**d)
    if name == "tweezers_and_kangaroo_tail":
        code += """
pairOf(src,w) =>
    eligible = src==ta.highest(src,math.min(bar_index+1,{length}))
    found = false
    for j = 1 to {limit}
        if na(w[j]) or w[j]<=0 or w<=0
            break
        largest = math.max(w,w[j])
        if eligible[j] and largest<=math.min(w,w[j])*1.5 and math.abs(src-src[j])<largest*0.2
            found := true
            break
        if src[j]>=src
            break
    found
bodyHigh = math.max(open,close)
bodyLow = math.min(open,close)
upperWick = high-bodyHigh
lowerWick = bodyLow-low
wsize = math.min(bar_index+1,{span})
isTop = high==ta.highest(high,wsize)
isBottom = low==ta.lowest(low,wsize)
trend = direction(isTop and not isBottom,isBottom and not isTop)
px = trend>0?high:low
float extremePoint = na
float swingIndex = na
flip = trend!=trend[1]
update = flip or (px-extremePoint[1])*trend>0
extremePoint := update?px:nz(extremePoint[1])
swingIndex := update?bar_index:nz(swingIndex[1])
anchor = ta.valuewhen(flip,extremePoint[1],0)
priorIndex = ta.valuewhen(flip,swingIndex[1],0)
unit = ta.atr(50)
minWick = math.max(3*(bodyHigh-bodyLow),2*ta.sma(upperWick,50))
ready = bodyHigh>bodyLow and bodyHigh<high[1] and bodyLow>low[1] and px==extremePoint and (px-anchor)*trend>5*unit and swingIndex-priorIndex>8
""".format(**d)
    if name == "adaptive_money_flow_index":
        code += """
flowValue = bar_index<{length} or directedFlow==0?na:rawMfi
float lowCluster = 20
float midCluster = 50
float highCluster = 80
if flowValue>0
    for j = 1 to {iterations}
        float s0 = 0
        float s1 = 0
        float s2 = 0
        int n0 = 0
        int n1 = 0
        int n2 = 0
        for i = 0 to {span}
            x = flowValue[i]
            dl = math.abs(x-lowCluster)
            dm = math.abs(x-midCluster)
            dh = math.abs(x-highCluster)
            if dl<dm and dl<dh
                n0 += 1
                s0 += x
            if dm<dl and dm<dh
                n1 += 1
                s1 += x
            if dh<dm and dh<dl
                n2 += 1
                s2 += x
        lowCluster := n0>0?s0/n0:na
        midCluster := n1>0?s1/n1:na
        highCluster := n2>0?s2/n2:na
else
    lowCluster := bar_index==0?20:lowCluster[1]
    midCluster := bar_index==0?50:midCluster[1]
    highCluster := bar_index==0?80:highCluster[1]
""".replace(
            "flowValue =",
            "directedFlow = math.sum(hlc3!=hlc3[1]?hlc3*volume:0,{length})\nrawMfi = ta.mfi(hlc3,{length})\nflowValue =",
        ).format(**d)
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
                if label in case["signals"] and not label.endswith("_state")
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
    for source in SOURCES.values():
        pine.archived(args.archive, source)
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
