"""Compare trailing analytical studies with independent NumPy and offline PineTS engines.

These are original equation checks on closed OHLCV bars, not TradingView exports.
All results, including the first unavailable rows, use the public validation gate.
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import validate_pine as pine
from tools import validate_tradingview as tv
from tools import validation_levels as levels

# Pine has no dependence on the Python implementation. Accumulate from raw bars
# so the checks exercise the window edges independently of pandas rolling().
HEADER = """//@version=6
indicator("Analytical windows", precision=12)
n = {length}
q = math.floor(n / 2)
k = 0.34 / (1.34 + (n+1.0)/(n-1))
float rs = 0.
float gk = 0.
float overnight = 0.
float overnight2 = 0.
float intrabar = 0.
float intrabar2 = 0.
float rv = 0.
float bp = 0.
float fourth = 0.
float up = 0.
float down = 0.
float five = 0.
float signTotal = 0.
float repeated = 0.
float flipped = 0.
float ups = 0.
float upsAgain = 0.
float zeros = 0.
float highMax = high
float lowMin = low
float upper = close[1]
float lower = close[1]
float age = 0.
float peak = close
float volTotal = 0.
float volSquared = 0.
float notional = 0.
float liquidity = 0.
float impact = 0.
float rotation = 0.
float spans = 0.
float trSum = 0.
float wt = 0.
float wtTotal = 0.
float logSlope = 0.
float xx = 0.
float xy = 0.
float yy = 0.
float curv = 0.
float curv2 = 0.
float priceSum = 0.
float greater = 0.
float ties = 0.
float sumReturn = 0.
float sumReturn2 = 0.
float priorVol = 0.
for i=0 to n-1
    r = math.log(close[i]/close[i+1])
    p = math.log(open[i]/close[i+1])
    d = math.log(close[i]/open[i])
    band = math.log(high[i]/low[i])
    rs += math.log(high[i]/open[i])*math.log(high[i]/close[i]) + math.log(low[i]/open[i])*math.log(low[i]/close[i])
    gk += band*band/2 - (2*math.log(2)-1)*d*d
    overnight += p
    overnight2 += p*p
    intrabar += d
    intrabar2 += d*d
    rv += r*r
    if i<n-1
        bp += math.abs(r*math.log(close[i+1]/close[i+2]))
    fourth += math.pow(r,4)
    up += math.pow(math.max(r,0),2)
    down += math.pow(math.min(r,0),2)
    if i<5
        five += r*r
    a = math.sign(close[i]-close[i+1])
    b = math.sign(close[i+1]-close[i+2])
    signTotal += a
    repeated += a*b>0?1:0
    flipped += a!=b?1:0
    ups += b>0?1:0
    upsAgain += a>0 and b>0?1:0
    zeros += a==0?1:0
    highMax := math.max(highMax,high[i])
    lowMin := math.min(lowMin,low[i])
    upper := math.max(upper,close[i+1])
    lower := math.min(lower,close[i+1])
    if close[i]>peak
        peak := close[i]
        age := i
    volTotal += volume[i]
    volSquared += volume[i]*volume[i]
    priorVol += volume[i+1]
    notional += close[i]*volume[i]
    liquidity += volume[i]/(high[i]-low[i])
    changeFraction = 10000*(close[i]-close[i+1])/close[i+1]
    sumReturn += changeFraction
    sumReturn2 += changeFraction*changeFraction
    impact += math.abs(changeFraction)/(10000*close[i]*volume[i])
    rotation += math.sign(high[i]-high[i+1])+math.sign(low[i]-low[i+1])
    spans += high[i]-low[i]
    trSum += math.max(high[i],close[i+1])-math.min(low[i],close[i+1])
    weight = math.exp(-4.5*i*i/(n*n))
    wt += weight
    wtTotal += close[i]*weight
    t = (n-1)/2.0-i
    logSlope += t*math.log(close[i])
    xx += t*t
    xy += t*(close[i]-close)
    yy += math.pow(close[i]-close,2)
    priceSum += close[i]-close
    polynomial = t*t-(n*n-1)/12.0
    curv += polynomial*(close[i]-close)
    curv2 += polynomial*polynomial
    greater += close>close[i]?1:0
    ties += close==close[i]?1:0
vwap = notional/volTotal
se = math.sqrt((yy-priceSum*priceSum/n-xy*xy/xx)/(n-2))
returnSD = math.sqrt((sumReturn2-sumReturn*sumReturn/n)/(n-1))
float volumeSS = 0.
float volumeThird = 0.
float autoXY = 0.
float autoXX = 0.
float autoYY = 0.
float touch = 0.
float numPairs = 0.
float concordant = 0.
float signedVolume = 0.
float signedVolume2 = 0.
float signedXY = 0.
float lagXY = 0.
float meanChange = (close-close[n])/n
float pastChange = (close[1]-close[n+1])/n
for i=0 to n-1
    cent = close[i]-vwap
    volumeSS += volume[i]*cent*cent/volTotal
    volumeThird += volume[i]*cent*cent*cent/volTotal
    if i<n-1
        left = volume[i]-(volTotal-volume[n-1])/(n-1)
        right = volume[i+1]-(volTotal-volume)/(n-1)
        autoXX += left*left
        autoYY += right*right
        autoXY += left*right
        for j=i+1 to n-1
            cmp = math.sign(close[i]-close[j])
            concordant += cmp
            numPairs += math.abs(cmp)
    touch += low[i]<=lowMin*1.005?1:0
    delta = close[i]-close[i+1]
    flow = volume[i]*math.sign(delta)
    signedVolume += flow
    signedVolume2 += flow*flow
    signedXY += (delta-meanChange)*flow
    lagXY += (delta-meanChange)*(close[i+1]-close[i+2]-pastChange)
m = {ar_length}
float arXX = 0.
float arXY = 0.
float arYY = 0.
float arX = 0.
float arY = 0.
float single = 0.
float single2 = 0.
float multi = 0.
float multi2 = 0.
float rising = 0.
float falling = 0.
float runs = 0.
float lastDirection = 0.
for i=0 to m-1
    currentReturn = 10000*math.log(close[i]/close[i+1])
    single += currentReturn
    single2 += currentReturn*currentReturn
    if i<m-3
        totalReturn = 10000*math.log(close[i]/close[i+4])
        multi += totalReturn
        multi2 += totalReturn*totalReturn
    if i<m-1
        arA = close[i+1]-close
        arB = close[i]-close
        arXX += arA*arA
        arXY += arA*arB
        arYY += arB*arB
        arX += arA
        arY += arB
    direction = math.sign(currentReturn)
    rising += direction>0?1:0
    falling += direction<0?1:0
    if direction!=0
        runs += direction!=lastDirection?1:0
        lastDirection := direction
sx = arXX-arX*arX/(m-1)
sy = arYY-arY*arY/(m-1)
phi = (arXY-arX*arY/(m-1))/sx
phiSE = math.sqrt((sy/sx-phi*phi)/(m-3))
expectedRuns = 2*rising*falling/(rising+falling)
anchor = {anchor}
anchorVolume = ta.cum(bar_index>=anchor-1?volume:0)
anchorWeighted = ta.cum(bar_index>=anchor-1?close*volume:0)

"""

# The first item gives the earliest evaluable offset from index n.
PLOTS = {
    "rogers_satchell_volatility": (-1, "math.sqrt(rs/n)"),
    "garman_klass_volatility": (-1, "math.sqrt(gk/n)"),
    "yang_zhang_volatility": (
        0,
        "math.sqrt((overnight2-overnight*overnight/n+k*(intrabar2-intrabar*intrabar/n))/(n-1)+(1-k)*rs/n)",
    ),
    "realized_bipower_variation": (0, "bp*math.pi/2"),
    "jump_variation": (0, "math.max(0,rv-bp*math.pi/2)"),
    "realized_quarticity": (0, "n*fourth/3"),
    "upside_semivariance": (0, "up/n"),
    "downside_semivariance": (0, "down/n"),
    "har_volatility_forecast": (
        0,
        "math.sqrt((rv/n+five/5+math.pow(math.log(close/close[1]),2))/3)",
    ),
    "path_consistency": (0, "signTotal/n"),
    "frog_in_pan_momentum": (0, "-math.sign(close-close[n])*signTotal/n"),
    "sign_persistence": (1, "repeated/n"),
    "transition_probabilities": (1, "upsAgain/ups"),
    "momentum_turnover": (1, "flipped/n"),
    "zero_return_fraction": (0, "zeros/n"),
    "skip_period_momentum": (1, "close[1]/close[n+1]-1"),
    "risk_adjusted_momentum": (0, "sumReturn/n/returnSD"),
    "return_reversal_score": (0, "(sumReturn/n-10000*(close-close[1])/close[1])/returnSD"),
    "momentum_breadth_by_horizon": (
        0,
        "((close>close[1]?1:0)+(close>close[q]?1:0)+(close>close[n]?1:0))/3",
    ),
    "price_level_age": (-1, "age"),
    "volume_clock_speed": (0, "n*volume/priorVol"),
    "volume_concentration": (-1, "volSquared/(volTotal*volTotal)"),
    "amihud_illiquidity": (0, "impact/n"),
    "high_low_liquidity_ratio": (-1, "liquidity/n"),
    "range_rotation_factor": (0, "rotation"),
    "congestion_density": (-1, "spans/n/(highMax-lowMin)"),
    "price_discovery_ratio": (0, "math.max(math.max(close-upper,lower-close),0)/(upper-lower)"),
    "vwap_distance_in_atr": (0, "(close-vwap)*n/trSum"),
    "vwap_drift": (0, "vwap/vwap[1]-1"),
    "gaussian_causal_filter": (-1, "wtTotal/wt"),
    "rolling_log_trend": (-1, "logSlope/xx"),
    "rolling_curvature": (-1, "2*curv/curv2"),
    "rolling_slope_tstat": (-1, "xy/math.sqrt(xx)/se"),
    "regression_residual_zscore": (-1, "(-priceSum/n-xy/xx*(n-1)/2)/se"),
    "percentile_rank": (-1, "(greater+(ties+1)/2)/n"),
    "volume_at_cost_skew": (-1, "volumeThird/math.pow(volumeSS,1.5)"),
    "volume_autocorrelation": (-1, "autoXY/math.sqrt(autoXX*autoYY)"),
    "support_touch_count": (-1, "touch"),
    "mann_kendall_trend": (-1, "concordant/math.sqrt(numPairs*n*(n-1)/2)"),
    "kyle_lambda_proxy": (0, "signedXY/(signedVolume2-signedVolume*signedVolume/n)"),
    "roll_spread_estimate": (1, "2*math.sqrt(math.max(-lagXY/(n-1),0))"),
    "turnover_velocity": (-1, "volTotal/1000000"),
    "rolling_ar1_coefficient": ("m-1", "phi"),
    "ou_half_life": ("m-1", "phi>0 and phi<1?-math.log(2)/math.log(phi):na"),
    "ou_equilibrium_distance": ("m-1", "phi>0 and phi<1?(phi*arX-arY)/((m-1)*(1-phi)):na"),
    "stationary_spread_test": ("m-1", "(phi-1)/phiSE"),
    "variance_ratio_test": (
        "m",
        "(multi2-multi*multi/(m-3))*(m-1)/(4*(m-4)*(single2-single*single/m))",
    ),
    "runs_test_zscore": (
        "m",
        "(runs-1-expectedRuns)/math.sqrt(expectedRuns*(expectedRuns-1)/(rising+falling-1))",
    ),
    "event_anchored_vwap": ("anchor-1", "anchorWeighted/anchorVolume"),
}
EXACT = {"support_touch_count", "price_level_age", "range_rotation_factor"}


def study(length: int) -> str:
    return HEADER.format(
        length=length, ar_length=30 if length == 20 else 17, anchor=1 if length == 20 else 9
    ) + "".join(
        f'plot(bar_index>=({offset if isinstance(offset, str) else length + offset}) ? ({expr}) : na,"{name}")\n'
        for name, (offset, expr) in PLOTS.items()
    )


def reference(bars: pd.DataFrame, n: int) -> pd.DataFrame:
    """Independent sliding arrays. Use direct polynomial fits and matrix projection."""
    o, h, low_price_value, c, v = (bars[key].to_numpy(dtype=float) for key in tv.BARS)
    result = pd.DataFrame(index=bars.index)

    def window(x):
        return np.lib.stride_tricks.sliding_window_view(x, n)

    def save(name, values):
        out = np.asarray(values, dtype=float)
        result[name] = np.pad(out, (len(c) - len(out), 0), constant_values=np.nan)

    def avg(x):
        return window(x).mean(axis=1)

    def std(x):
        return x.std(axis=1, ddof=1)

    rs = avg(
        np.log(h / o) * np.log(h / c) + np.log(low_price_value / o) * np.log(low_price_value / c)
    )
    gk = avg(0.5 * np.log(h / low_price_value) ** 2 - (np.log(4) - 1) * np.log(c / o) ** 2)
    save("rogers_satchell_volatility", np.sqrt(rs))
    save("garman_klass_volatility", np.sqrt(gk))
    k = 0.34 / (1.34 + (n + 1) / (n - 1))
    save(
        "yang_zhang_volatility",
        np.sqrt(
            std(window(np.log(o[1:] / c[:-1]))) ** 2
            + k * std(window(np.log(c[1:] / o[1:]))) ** 2
            + (1 - k) * rs[1:]
        ),
    )
    logs = window(np.log(c[1:] / c[:-1]))
    bp = (np.pi / 2) * np.abs(logs[:, :-1] * logs[:, 1:]).sum(axis=1)
    save("realized_bipower_variation", bp)
    save("jump_variation", np.maximum(0, (logs**2).sum(axis=1) - bp))
    save("realized_quarticity", (logs**4).sum(axis=1) * n / 3)
    save("upside_semivariance", np.mean(np.maximum(logs, 0) ** 2, axis=1))
    save("downside_semivariance", np.mean(np.minimum(logs, 0) ** 2, axis=1))
    save(
        "har_volatility_forecast",
        np.sqrt(np.mean([(logs[:, -width:] ** 2).mean(axis=1) for width in (1, 5, n)], axis=0)),
    )
    signs = np.sign(np.diff(c))
    save("path_consistency", avg(signs))
    save("frog_in_pan_momentum", np.sign(c[:-n] - c[n:]) * avg(signs))
    save("sign_persistence", avg(signs[1:] * signs[:-1] > 0))
    with np.errstate(invalid="ignore"):
        save(
            "transition_probabilities",
            avg((signs[1:] > 0) & (signs[:-1] > 0)) / avg(signs[:-1] > 0),
        )
    save("momentum_turnover", avg(np.diff(signs) != 0))
    save("zero_return_fraction", avg(signs == 0))
    save("skip_period_momentum", c[n:-1] / c[: -n - 1] - 1)
    simple = c[1:] / c[:-1] - 1
    save("risk_adjusted_momentum", avg(simple) / std(window(simple)))
    save("return_reversal_score", (avg(simple) - simple[n - 1 :]) / std(window(simple)))
    save(
        "momentum_breadth_by_horizon",
        np.mean([c[n:] > c[n - j : -j] for j in (1, n // 2, n)], axis=0),
    )
    prices = window(c)
    save("price_level_age", np.argmax(prices[:, ::-1], axis=1))
    save("volume_clock_speed", v[n:] / avg(v)[:-1])
    weights = window(v) / window(v).sum(axis=1, keepdims=True)
    save("volume_concentration", (weights**2).sum(axis=1))
    save("amihud_illiquidity", avg(np.abs(simple) / (c[1:] * v[1:])))
    save("high_low_liquidity_ratio", avg(v / (h - low_price_value)))
    save(
        "range_rotation_factor",
        window(np.sign(np.diff(h)) + np.sign(np.diff(low_price_value))).sum(axis=1),
    )
    save(
        "congestion_density",
        avg(h - low_price_value) / (window(h).max(axis=1) - window(low_price_value).min(axis=1)),
    )
    upper, lower = prices[:-1].max(axis=1), prices[:-1].min(axis=1)
    save("price_discovery_ratio", abs(c[n:] - np.clip(c[n:], lower, upper)) / (upper - lower))
    vwap = (weights * prices).sum(axis=1)
    ranges = np.maximum.reduce(
        [h[1:] - low_price_value[1:], abs(h[1:] - c[:-1]), abs(low_price_value[1:] - c[:-1])]
    )
    save("vwap_distance_in_atr", (c[n:] - vwap[1:]) / avg(ranges))
    save("vwap_drift", vwap[1:] / vwap[:-1] - 1)
    t = np.arange(n, dtype=float)
    save(
        "gaussian_causal_filter",
        np.average(prices, axis=1, weights=np.exp(-0.5 * ((t[::-1] * 3) / n) ** 2)),
    )
    design = np.column_stack([np.ones(n), t])
    inverse = np.linalg.pinv(design)
    save("rolling_log_trend", inverse[1] @ np.log(prices).T)
    save("rolling_curvature", 2 * np.linalg.pinv(np.column_stack([design, t**2]))[2] @ prices.T)
    fit = inverse @ prices.T
    errors = prices.T - design @ fit
    sd = np.linalg.norm(errors, axis=0) / np.sqrt(n - 2)
    save("rolling_slope_tstat", fit[1] / (sd * np.linalg.norm(inverse[1])))
    save("regression_residual_zscore", errors[-1] / sd)
    save(
        "percentile_rank",
        ((prices <= prices[:, [-1]]).sum(axis=1) + (prices < prices[:, [-1]]).sum(axis=1) + 1)
        / (2 * n),
    )

    deviations = prices - vwap[:, None]
    save(
        "volume_at_cost_skew",
        (weights * deviations**3).sum(axis=1) / (weights * deviations**2).sum(axis=1) ** 1.5,
    )

    def center(x):
        return x - x.mean(axis=1, keepdims=True)

    x, y = center(window(v)[:, :-1]), center(window(v)[:, 1:])
    save(
        "volume_autocorrelation",
        (x * y).sum(axis=1) / np.linalg.norm(x, axis=1) / np.linalg.norm(y, axis=1),
    )
    lows = window(low_price_value)
    save("support_touch_count", (lows <= 1.005 * lows.min(axis=1, keepdims=True)).sum(axis=1))
    left, right = np.triu_indices(n, 1)
    pairs = np.sign(prices[:, right] - prices[:, left])
    save(
        "mann_kendall_trend",
        pairs.sum(axis=1) / np.sqrt(len(left) * np.count_nonzero(pairs, axis=1)),
    )
    flow = center(window(v[1:] * np.sign(np.diff(c))))
    differences = center(window(np.diff(c)))
    save("kyle_lambda_proxy", (flow * differences).sum(axis=1) / (flow**2).sum(axis=1))
    save(
        "roll_spread_estimate",
        2 * np.sqrt(np.maximum(0, -(differences[1:] * differences[:-1]).sum(axis=1) / (n - 1))),
    )
    save("turnover_velocity", window(v).sum(axis=1) / 1e6)
    m = 30 if n == 20 else 17

    def lagged(x):
        return np.lib.stride_tricks.sliding_window_view(x, m)

    panel = lagged(c)
    prev, post = panel[:, :-1], panel[:, 1:]
    dev = center(prev)
    phi = (dev * center(post)).sum(axis=1) / (dev**2).sum(axis=1)
    se = (
        np.linalg.norm(center(post) - phi[:, None] * dev, axis=1)
        / np.linalg.norm(dev, axis=1)
        / np.sqrt(m - 3)
    )
    save("rolling_ar1_coefficient", phi)
    stable = np.where((phi > 0) & (phi < 1), phi, np.nan)
    save("ou_half_life", np.log(0.5) / np.log(stable))
    save(
        "ou_equilibrium_distance",
        panel[:, -1] - (post.mean(axis=1) - stable * prev.mean(axis=1)) / (1 - stable),
    )
    save("stationary_spread_test", (phi - 1) / se)
    r = lagged(np.diff(np.log(c)))
    multi = np.lib.stride_tricks.sliding_window_view(r, 4, axis=1).sum(axis=2)
    save("variance_ratio_test", np.var(multi, axis=1, ddof=1) / (4 * np.var(r, axis=1, ddof=1)))
    runs = []
    for row in r:
        trend = np.sign(row[row != 0])
        pos = np.sum(trend > 0)
        expected = 2 * pos * (len(trend) - pos) / len(trend)
        runs.append(
            (np.count_nonzero(np.diff(trend)) - expected)
            / np.sqrt(expected * (expected - 1) / (len(trend) - 1))
        )
    save("runs_test_zscore", runs)
    start = 0 if n == 20 else 8
    save("event_anchored_vwap", np.cumsum((v * c)[start:]) / np.cumsum(v[start:]))
    return result[list(PLOTS)]


def validate(bars: pd.DataFrame, runtime: Path, root: Path, alternate: bool) -> bool:
    n = 13 if alternate else 20
    code = study(n)

    # Each input, prefix and modified suffix is independently evaluated. All plots
    # sharing those exact inputs can reuse a single engine invocation.
    def cached(run):
        results = {}

        def evaluate(frame):
            key = hashlib.sha256(frame.to_numpy().tobytes() + frame.index.asi8.tobytes()).digest()
            if key not in results:
                results[key] = run(frame)
            return results[key]

        return evaluate

    formula = cached(lambda data: reference(data, n))
    engine = cached(lambda data: pine.execute(data, "pinets", runtime, list(PLOTS), code))
    source = {
        "runner": tv.sha(pine.PROJECT / "pinets.cjs"),
        "version": pine.VERSIONS["pinets"],
        "oracle": tv.sha(Path(__file__)),
    }
    passed = True
    for name in PLOTS:
        field = "anchor" if name == "event_anchored_vwap" else "length"
        baseline = 1 if field == "anchor" else 30 if isinstance(PLOTS[name][0], str) else 20
        alternate_value = {1: 9, 30: 17, 20: 13}[baseline]
        if inspect.signature(getattr(tv.bta, name)).parameters[field].default != baseline:
            raise ValueError(f"Unexpected default for {name}")
        key = name + ("_alt" if alternate else "")
        spec = {
            "id": key,
            "name": name,
            "params": {field: alternate_value} if alternate else {},
            "outputs": {name: name},
            "signals": [name] if name in EXACT else [],
            "new_indicator": True,
            "decimals": 12,
        }
        a = pine.run_case(
            root / key / "formula",
            bars,
            spec,
            dict(source, provider="Independent formula"),
            formula,
            "mathematical",
        )
        b = pine.run_case(
            root / key / "engine",
            bars,
            spec,
            dict(source, provider="PineTS", sha256=hashlib.sha256(code.encode()).hexdigest()),
            engine,
            "external",
        )
        verdict = levels.assess([a, b])
        print(key, verdict["level"], verdict["status"], flush=True)
        passed &= verdict["level"] == "V3" and verdict["status"] == "PASS"
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinets", type=Path, default=tv.ROOT / ".pine-env/node_modules/pinets")
    parser.add_argument("--output", type=Path, help="Fresh evidence directory outside the checkout")
    args = parser.parse_args()
    bars = pine.datasets()["btc"].iloc[:-1]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if args.output:
            root = args.output.resolve()
            if root.is_relative_to(tv.ROOT):
                parser.error("Keep review files outside the checkout")
            root.mkdir(parents=True)
        results = [validate(bars, args.pinets.resolve(), root, alt) for alt in (False, True)]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
