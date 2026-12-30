"""Fixed local Pine probes and independent scalar contracts for dense bars."""

import math
from statistics import fmean, linear_regression, pstdev

import pandas as pd

NAN = float("nan")
EVENTS = {
    "barssince",
    "cross",
    "crossover",
    "crossunder",
    "missing",
    "buy",
    "sell",
    "entry",
    "Entry",
    "shade",
}
PREFIX = '//@version=6\nindicator("Offline verification")\n'
BANDS = ["middle", "upper", "lower"]
CHANNEL = ["basis", "top", "bottom"]
MACD = ["macd", "signal", "hist"]


def study(n):
    """Use a closed set of expressions. No user or archive code enters these probes."""
    if n not in (5, 14):
        raise ValueError("Unsupported probe length")
    expressions = {
        op: f"ta.{op}(close, n)"
        for op in "sma ema wma rma stdev highest lowest rsi hma roc mom change vwma percentrank".split()
    }
    expressions.update({op: f"ta.{op}(close, open)" for op in ("cross", "crossover", "crossunder")})
    expressions.update(
        atr="ta.atr(n)",
        tr="ta.tr(true)",
        strict_tr="ta.tr",
        linreg="ta.linreg(close, n, 1)",
        stoch="ta.stoch(close, high, low, n)",
        pivothigh="ta.pivothigh(high, 2, 2)",
        pivotlow="ta.pivotlow(low, 2, 2)",
        history="close[3]",
        missing="na(close[3])",
        fallback="nz(close[3], -1)",
        hl2="hl2",
        hlc3="hlc3",
        ohlc4="ohlc4",
    )
    for op in ("abs", "sqrt", "log", "floor", "ceil"):
        expressions[op] = f"math.{op}(close)" if op != "abs" else "math.abs(close - open)"
    expressions["exp"] = "math.exp(close / 1000000)"
    for op in ("avg", "max", "min"):
        expressions[op] = f"math.{op}(open, close)"
    code = PREFIX + f"n = {n}\n"
    code += "[mid, up, dn] = ta.bb(close, n, 2)\n"
    code += "[center, cap, base] = ta.kc(close, n, 1.5)\n"
    code += "[osc, sig, delta] = ta.macd(close, 12, 26, 9)\n"
    expressions.update(
        zip(BANDS + CHANNEL + MACD, "mid up dn center cap base osc sig delta".split())
    )
    for key, expression in expressions.items():
        if key in EVENTS:
            expression = f"({expression} ? 1 : 0)"
        code += f'plot({expression}, title="{key}")\n'
    return code


SIGNAL_STUDY = (
    PREFIX
    + """
spread(x, y) => x - y
d = spread(close, open)
up = d > 0 and d[1] <= 0
down = d < 0 and d[1] >= 0
var float held = na
if up
    held := close
plot(held, title="held")
plotshape(up, title="buy", offset=-1)
plotchar(down, title="sell")
alertcondition(up, title="entry")
shade = d > 0
bgcolor(shade ? color.green : na)
"""
)


def signal_reference(frame):
    rows = []
    previous = held = NAN
    for c, o in zip(frame.close, frame.open):
        value = c - o
        up, down = previous <= 0 < value, previous >= 0 > value
        if up:
            held = c
        rows.append((held, up, down, up, value > 0))
        previous = value
    return pd.DataFrame(rows, index=frame.index, columns=["held", "buy", "sell", "entry", "shade"])


def ema(previous, values, n):
    """Native v6 starts with the arithmetic mean of n observed samples."""
    if len(values) < n:
        return NAN
    if len(values) == n:
        return fmean(values)
    return previous + 2 * (values[-1] - previous) / (n + 1)


def wma(values, length):
    if len(values) < length:
        return NAN
    return math.fsum(i * x for i, x in enumerate(values[-length:], 1)) / (length * (length + 1) / 2)


def scalar(frame, n):
    """Calculate bar by bar without the parser, compiler, pandas windows or TA libraries."""
    closes, highs, lows, volume, spans, reduced, rows = [], [], [], [], [], [], []
    fast = slow = signal = smooth = channel = atr = rma = prior = NAN
    lines = []
    last_side = 0
    stochastic = NAN
    gains = losses = 0.0
    for i, (o, h, low_price_value, c, v) in enumerate(frame.itertuples(index=False, name=None)):
        prev = closes[-1] if i else NAN
        change = c - prev
        if i:
            gains = gains * (1 - 1 / n if i > n else 1) + max(change, 0)
            losses = losses * (1 - 1 / n if i > n else 1) + max(-change, 0)
        closes.append(c)
        highs.append(h)
        lows.append(low_price_value)
        volume.append(v)
        tr = max(h, prev) - min(low_price_value, prev) if i else h - low_price_value
        spans.append(tr)
        channel = ema(channel, spans[1:], n)
        smooth = ema(smooth, closes, n)
        fast, slow = ema(fast, closes, 12), ema(slow, closes, 26)
        line = fast - slow
        if i >= 25:
            lines.append(line)
        signal = ema(signal, lines, 9)
        window = closes[-n:]
        lo, hi = min(lows[-n:]), max(highs[-n:])
        diff = c - o
        up, down = prior <= 0 < diff, prior >= 0 > diff
        cross = last_side * diff < 0
        if diff:
            last_side = diff
        prior = diff
        mean = dev = fitted = weighted = NAN
        if i + 1 >= n:
            if hi > lo:
                stochastic = 100 * (c - lo) / (hi - lo)
            mean = fmean(window)
            dev = pstdev(window)
            slope, intercept = linear_regression(range(n), window)
            fitted = intercept + (n - 2) * slope
            vol = volume[-n:]
            if sum(vol):
                weighted = math.fsum(x * y for x, y in zip(window, vol)) / math.fsum(vol)
            rma = mean if i + 1 == n else rma + (c - rma) / n
            atr = fmean(spans) if i + 1 == n else atr + (tr - atr) / n
        momentum = c - closes[i - n] if i >= n else NAN
        reduced.append(2 * wma(closes, n // 2) - wma(closes, n))
        ph = pl = NAN
        if i >= 4:
            if highs[-3] == max(highs[-5:]) and highs[-3] > max(highs[-2:]):
                ph = highs[-3]
            if lows[-3] == min(lows[-5:]) and lows[-3] < min(lows[-2:]):
                pl = lows[-3]
        rows.append(
            dict(
                sma=mean,
                ema=smooth,
                wma=wma(window, n),
                rma=rma,
                stdev=dev,
                highest=max(window) if i + 1 >= n else NAN,
                lowest=min(window) if i + 1 >= n else NAN,
                atr=atr,
                tr=tr,
                strict_tr=tr if i else NAN,
                rsi=100 * gains / (gains + losses) if i >= n and gains + losses else NAN,
                hma=wma(reduced, math.isqrt(n)),
                vwma=weighted,
                linreg=fitted,
                roc=100 * momentum / closes[i - n] if i >= n and closes[i - n] else NAN,
                mom=momentum,
                change=momentum,
                percentrank=100 * sum(x <= c for x in closes[i - n : i]) / n if i >= n else NAN,
                stoch=stochastic,
                history=closes[i - 3] if i >= 3 else NAN,
                missing=i < 3,
                fallback=closes[i - 3] if i >= 3 else -1,
                hl2=(h + low_price_value) / 2,
                hlc3=fmean([h, low_price_value, c]),
                ohlc4=fmean([o, h, low_price_value, c]),
                cross=cross,
                crossover=up,
                crossunder=down,
                pivothigh=ph,
                pivotlow=pl,
                abs=abs(diff),
                sqrt=math.sqrt(c),
                log=math.log(c),
                floor=math.floor(c),
                ceil=math.ceil(c),
                exp=math.exp(c / 1000000),
                avg=(o + c) / 2,
                max=max(o, c),
                min=min(o, c),
                middle=mean,
                upper=mean + 2 * dev,
                lower=mean - 2 * dev,
                basis=smooth,
                top=smooth + 1.5 * channel,
                bottom=smooth - 1.5 * channel,
                macd=line,
                signal=signal,
                hist=line - signal,
            )
        )
    return pd.DataFrame(rows, index=frame.index)


def bamboo(frame, n):
    """Existing public calculations with explicit matching seed and range variants."""
    import bamboo_ta as ta

    c = frame.close
    result = pd.DataFrame(
        dict(
            sma=ta.simple_moving_average(c, length=n),
            ema=ta.exponential_moving_average(c, length=n),
            wma=ta.weighted_moving_average(c, length=n),
            hma=ta.hull_moving_average(c, period=n),
            rsi=ta.relative_strength_index(c, period=n, tradingview=True),
            atr=ta.average_true_range(frame.high, frame.low, c, length=n, tradingview=True),
            roc=ta.rate_of_change(c, period=n),
            mom=ta.momentum(c, length=n),
            vwma=ta.volume_weighted_moving_average(c, frame.volume, length=n),
        )
    )
    bb = ta.bollinger_bands(c, length=n, stable=True)
    result[BANDS] = bb[["bb_middle", "bb_upper", "bb_lower"]]
    result[MACD] = ta.moving_average_convergence_divergence(c, fast=12, slow=26, signal=9)
    return result


GAPS = (
    PREFIX
    + """x = close == 3 ? na : close
plot(ta.sma(x, 3), "sma")
plot(ta.ema(x, 3), "ema")
plot(ta.rma(x, 3), "rma")
plot(ta.wma(x, 3), "wma")
plot(ta.stdev(x, 3), "stdev")
plot(ta.rsi(x, 3), "rsi")
"""
)


def missing_case(frame):
    """Fixed skip-missing contract. Keep the two missing intermediate rows in place."""
    bars = frame.iloc[:8].copy()
    bars["close"] = [1.0, 2.0, 3.0, 4.0, 5.0, 3.0, 6.0, 7.0]
    for col, delta in (("open", 0), ("high", 0.5), ("low", -0.5)):
        bars[col] = bars.close + delta
    # Eight hand-derived bars. WMA carries the prior price inside its
    # window. RSI first has three adjacent changes at index seven.
    rows = [
        (NAN,) * 6,
        (NAN,) * 6,
        (NAN,) * 6,
        (7 / 3, 7 / 3, 7 / 3, 3.0, pstdev([1, 2, 4]), NAN),
        (11 / 3, 11 / 3, 29 / 9, 25 / 6, pstdev([2, 4, 5]), NAN),
        (11 / 3, NAN, NAN, NAN, pstdev([2, 4, 5]), NAN),
        (5.0, 29 / 6, 112 / 27, 33 / 6, pstdev([4, 5, 6]), NAN),
        (6.0, 71 / 12, 413 / 81, 38 / 6, pstdev([5, 6, 7]), 100.0),
    ]
    return bars, pd.DataFrame(
        rows, index=bars.index, columns=["sma", "ema", "rma", "wma", "stdev", "rsi"]
    )


def boundary_case(frame):
    """Flat prices, tied pivot, zero volume and transitions from equality."""
    bars = frame.iloc[:16].copy()
    prices = [5.0, 5.0, 5.0, 7.0, 7.0, 4.0, 3.0, 3.0, 5.0, 6.0, 4.0, 6.0, 6.0, 5.0, 5.0, 5.0]
    for key in ("high", "low", "close"):
        bars[key] = prices
    bars["open"] = 5.0
    bars["high"] = bars.high.clip(lower=5)
    bars["low"] = bars.low.clip(upper=5)
    bars["volume"] = [0.0] * 6 + [1.0] * 10
    return bars


# Independent expected output order. A dropped or renamed plot is a contract failure.
ORDER = """sma ema wma rma stdev highest lowest rsi hma roc mom change vwma percentrank
cross crossover crossunder atr tr strict_tr linreg stoch pivothigh pivotlow history missing
fallback hl2 hlc3 ohlc4 abs sqrt log floor ceil exp avg max min middle upper lower basis
top bottom macd signal hist""".split()


ROUTES = (
    PREFIX
    + """buy = close > open
plot(close, "Price")
alertcondition(buy, "Entry")
bgcolor(buy ? color.green : na)
"""
)


DISTRIBUTION = (
    PREFIX
    + """
hit = close > open
plot(ta.variance(close, 5), "variance")
plot(ta.percentile_nearest_rank(close, 5, 25), "nearest")
plot(ta.percentile_linear_interpolation(close, 5, 25), "linear")
plot(ta.valuewhen(hit, close, 1), "valuewhen")
plot(ta.barssince(hit), "barssince")
"""
)


def distribution_case(frame):
    """Integer inputs isolate interpolation, skipped events and a prior occurrence."""
    from statistics import pvariance

    bars = frame.iloc[:96].copy()
    prices = [2.0, 2.0, 7.0, 8.0, 1.0, 3.0, 9.0, 5.0, 4.0, 1.0, 8.0, 4.0] * 8
    bars["open"] = 5.0
    bars["close"] = prices
    bars["high"] = bars.close.clip(lower=5)
    bars["low"] = bars.close.clip(upper=5)
    hits, rows = [], []
    for i, price in enumerate(prices):
        if price > 5:
            hits.append(i)
        var = rank = linear = NAN
        if i >= 4:
            window = sorted(prices[i - 4 : i + 1])
            var = pvariance(window)
            rank = window[1]
            linear = (window[0] + 3 * window[1]) / 4
        rows.append(
            (
                var,
                rank,
                linear,
                prices[hits[-2]] if len(hits) >= 2 else NAN,
                i - hits[-1] if hits else NAN,
            )
        )
    return bars, pd.DataFrame(
        rows, index=bars.index, columns=["variance", "nearest", "linear", "valuewhen", "barssince"]
    )


def active_wave(frame):
    """Keep the original flat-body control and vary only the opening price here."""
    bars = frame.copy()
    # Two positive bodies, two negative bodies. No equality ambiguity.
    bars["open"] = bars.close + [0.25 if i % 4 < 2 else -0.25 for i in range(len(bars))]
    if not bars.open.between(bars.low, bars.high).all():
        raise ValueError("Active wave exceeds the high-low envelope")
    return bars
